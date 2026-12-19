"""Shared, private chat flow. External media is never sent to AI automatically."""
import json, re, secrets, tempfile, time
from pathlib import Path
from app import config
from app.db.models import tx
from app.dispatch.broadcaster import create_in, respond_in, get, cancel_in
from app.knowledge.catalogue import resolve,search
from app.matching.geo import point
from app.understanding.schema import inspect

def adapter():
    if config.CHANNEL=="telegram":
        from app.channels import telegram
        return telegram
    if config.CHANNEL=="whatsapp":
        from app.channels import whatsapp
        return whatsapp
    raise RuntimeError("Practice mode has no external channel")

def read_session(t,owner):
    s=t.one("SELECT * FROM sessions WHERE owner=?",(owner,))
    return json.loads(s["payload"]) if s and s["expires"]>time.time() else {}

def save_session(t,owner,s):
    t.run("""INSERT INTO sessions VALUES(?,?,?) ON CONFLICT(owner) DO UPDATE
          SET payload=excluded.payload,expires=excluded.expires""",(owner,json.dumps(s),time.time()+600))

def media_read(media,voice,cloud):
    if voice and not cloud and not config.env("WHISPER_MODEL"): return None
    raw=adapter().download(media)
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/("note.ogg" if voice else "label.jpg")
        p.write_bytes(raw)
        return inspect(p,voice,cloud)

def receive(event):
    if config.DEMO: raise ValueError("External messages disabled")
    owner=str(event["owner"])
    channel=config.CHANNEL
    started=time.time()
    with tx(True) as t:
        if not t.run("INSERT INTO inbox VALUES(?,?) ON CONFLICT DO NOTHING",
                     (channel+":"+event["id"],started)).rowcount: return
        s=read_session(t,owner)
    def send(text,buttons=None):
        with tx(True) as t: t.send(channel,owner,text,buttons)
    if event.get("ack"):
        try: adapter().call("answerCallbackQuery",callback_query_id=event["ack"])
        except Exception: pass
    action=event.get("action","")
    text=event.get("text","").strip()
    try:
        if action:
            op,_,did=action.partition(":")
            if op in ("accept","reject","yes","no"):
                with tx(True) as t:
                    status=respond_in(t,did,op,owner)
                    if status=="pending": t.send(channel,owner,"Response recorded.")
                return
            if not did or did!=s.get("nonce"): raise ValueError("Expired selection. Send the label again.")
            with tx(True) as t:
                current=read_session(t,owner)
                if current.get("nonce")!=did: raise ValueError("Expired selection")
                save_session(t,owner,{"origin":s.get("origin")})
                if op=="confirm" and s.get("code"):
                    create_in(t,owner,s["code"],s["urgency"],s.get("origin"),s["started"])
                    return
            if op=="cancel": return send("Cancelled. No request was sent.")
            if op!="cloud" or not s.get("media"): raise ValueError("Invalid button")
        elif "location" in event:
            with tx(True) as t: save_session(t,owner,{"origin":point(*event["location"])})
            return send("Location set for this session. Send the full part number.")
        elif text.lower()=="/id":
            return send("Your channel ID is "+owner+". Give it privately to the operator for supplier linking.")
        elif text.startswith(("/status ","/cancel ")):
            rid=text.split()[-1]
            with tx(True) as t:
                r=get(t,rid)
                if r["requester"]!=owner: raise ValueError("Private request")
                if text.startswith("/cancel "): cancel_in(t,rid,owner)
                else:
                    details=""
                    if r["winner"]:
                        h=t.one("SELECT name,area,contact FROM businesses WHERE id=?",(r["winner"],))
                        details=f" · {r['offered']} · {h['name']} · {h['area']} · {h['contact']}"
                    t.send(channel,owner,r["code"]+" · "+r["status"]+details)
            return
        elif text=="/shorter":
            return send("Use a voice note of 30 seconds or less.")
        elif text.startswith("/") or (not text and not event.get("media")):
            return send("Send 6205-2RS or LINE DOWN 6205-2RS, a photo or a short voice note. Share a location first to change the search origin. Use /id for registration, /status ID or /cancel ID.")
        else:
            s={"origin":s.get("origin"),"started":started,"urgency":"line down" if re.search(r"\bline down\b",text,re.I) else "normal"}
            with tx(True) as t: save_session(t,owner,s)
        nonce=secrets.token_hex(6)
        if event.get("media") or action:
            cloud=bool(action)
            if not cloud: s.update(media=event["media"],voice=event["voice"])
            try: result=media_read(s["media"],s["voice"],cloud)
            except Exception: result=None
            if result and result.hint: return send(result.hint+" No request sent.")
            if not result or len(result.candidates)!=1:
                if not cloud and config.env("GEMINI_API_KEY"):
                    s.update(nonce=nonce)
                    with tx(True) as t:
                        save_session(t,owner,s)
                        t.send(channel,owner,"No unique local code. Upload this media to Google Gemini? Use only authorized non-sensitive demo media. Free-tier data may be reviewed.",
                               [["Upload to Gemini","cloud:"+nonce],["Cancel","cancel:"+nonce]])
                    return
                category=(result.category if result else "unknown")
                return send(f"Could not verify one complete code. Category hint: {category}. Type the full label. No request sent.")
            code=result.candidates[0]
            heading=f"{result.method} suggestion · {result.category}"
        else:
            typed=re.sub(r"\bline down\b","",text,flags=re.I).strip()
            code=resolve(typed)
            if not code:
                hints=", ".join(p["code"] for p in search(typed)[:3])
                return send("No exact match. Check the marking and type the full code. Search hints only: "+(hints or "none"))
            heading="Catalogue match"
        s.pop("media",None)
        s.update(code=code,nonce=nonce)
        with tx(True) as t:
            save_session(t,owner,s)
            t.send(channel,owner,f"{heading} · {code} · {s['urgency']}. Verify the exact marking before sending.",
                   [["Confirm and search","confirm:"+nonce],["Cancel","cancel:"+nonce]])
    except ValueError as ex:
        send(str(ex)[:150])

def drain():
    """Single worker. Never resend an ambiguous external delivery automatically."""
    for _ in range(12):
        with tx(True) as t:
            row=t.one("SELECT * FROM outbox WHERE state='queued' ORDER BY created,id LIMIT 1",lock=True)
            if not row: return
            if row["did"]:
                invite=t.one("SELECT state FROM dispatches WHERE id=?",(row["did"],))
                if not invite or invite["state"]!="waiting":
                    t.run("UPDATE outbox SET state='obsolete' WHERE id=?",(row["id"],))
                    continue
            t.run("UPDATE outbox SET state='sending' WHERE id=?",(row["id"],))
        try:
            adapter().send(row["recipient"],row["body"],json.loads(row["buttons"]))
            state="sent"
        except Exception:
            state="failed"
        with tx(True) as t:
            t.run("UPDATE outbox SET state=? WHERE id=?",(state,row["id"]))
            if state=="failed" and row["did"]:
                try: respond_in(t,row["did"],"failed",row["recipient"])
                except ValueError: pass
