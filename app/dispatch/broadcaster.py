import time
from app import config
from app.db.models import tx,uid
from app.knowledge.catalogue import resolve
from app.matching.ranker import rank
from app.matching.geo import point
from app.dispatch.lock import finish

def get(t,rid,lock=False):
    r=t.one("SELECT * FROM requests WHERE id=?",(rid,),lock=lock)
    if not r: raise ValueError("Unknown request")
    return r

def invite(t,r,d,now):
    if t.run("UPDATE dispatches SET state='waiting',sent=? WHERE id=? AND state='queued'",
             (now,d["id"])).rowcount!=1: return
    label="Offer for review" if d["relation"]=="conditional" else "Yes"
    text=(f"#{r['id']} {r['urgency']} · Need {r['code']}. Can you supply {d['item']}?\n"
          f"{d['reason'].split(' Distance')[0]} Confirm current availability.")
    t.send(r["channel"],d["target"],text,[[label,"yes:"+d["id"]],["No","no:"+d["id"]]],r["id"],d["id"])
    t.event(r["id"],"invited "+d["business"])

def advance(t,r,now,widen=False):
    states=t.all("SELECT * FROM dispatches WHERE rid=? ORDER BY score DESC",(r["id"],))
    active=any(d["state"] in ("waiting","review") for d in states)
    queued=[d for d in states if d["state"]=="queued"]
    if queued and (widen or not active):
        for d in queued: invite(t,r,d,now)
        t.run("UPDATE requests SET widened=1 WHERE id=?",(r["id"],))
    elif not queued and not active:
        status="no_match" if not states else ("unreachable" if all(d["state"]=="failed" for d in states) else "declined")
        return finish(t,r,status,now)
    return "pending"

def create_in(t,owner,code,urgency="normal",origin=None,started=None):
    code=resolve(code)
    if not code: raise ValueError("Unknown code. Check the complete label, including its suffix.")
    if urgency not in ("normal","line down"): raise ValueError("Unknown priority")
    now=time.time()
    lat,lon=point(*(origin or config.ORIGIN))
    rid=uid()
    urgent=urgency=="line down"
    t.run("""INSERT INTO requests(id,requester,channel,code,urgency,lat,lon,created,ends,status)
             VALUES(?,?,?,?,?,?,?,?,?,'pending')""",
          (rid,owner,config.CHANNEL,code,urgency,lat,lon,min(now,started or now),now+(300 if urgent else 900)))
    r=get(t,rid)
    t.event(rid,"created")
    ranked=rank(t,r,now)
    t.send(r["channel"],owner,f"#{rid} · {code} · {urgency}. Eligible holders: {len(ranked)}. /status {rid}",rid=rid)
    for i,h in enumerate(ranked):
        did=uid()
        t.run("""INSERT INTO dispatches(id,rid,business,target,item,relation,reason,score,km,state)
                 VALUES(?,?,?,?,?,?,?,?,?,'queued')""",
              (did,rid,h["id"],h["address"],h["item"],h["relation"],h["reason"],h["score"],h["km"]))
        if i < (3 if urgent else 2):
            invite(t,r,t.one("SELECT * FROM dispatches WHERE id=?",(did,)),now)
    advance(t,r,now)
    return rid

def create(*args,**kwargs):
    with tx(True) as t: return create_in(t,*args,**kwargs)

def respond_in(t,did,action,actor):
    ref=t.one("SELECT rid FROM dispatches WHERE id=?",(did,))
    if not ref: raise ValueError("Unknown invitation")
    r=get(t,ref["rid"],True)
    now=time.time()
    if r["status"]!="pending": raise ValueError("Request already closed.")
    if now>=r["ends"]: return finish(t,r,"expired",now)
    d=t.one("SELECT * FROM dispatches WHERE id=?",(did,))
    if action in ("accept","reject"):
        if actor!=r["requester"] or d["state"]!="review": raise ValueError("Invalid review")
        if action=="accept":
            return finish(t,r,"confirmed",now,d)
        t.run("UPDATE dispatches SET state='rejected' WHERE id=?",(did,))
    elif action in ("yes","no","failed"):
        if d["state"]!="waiting" or actor!=d["target"]: raise ValueError("Invalid or repeated response")
        h=t.one("SELECT * FROM businesses WHERE id=?",(d["business"],))
        if h["address"]!=actor or not h["verified"]: raise ValueError("Account is not linked")
        if action=="yes":
            if d["relation"]!="inquiry":
                stock=t.one("SELECT qty FROM stock_items WHERE business=? AND code=?",(d["business"],d["item"]),True)
                if not stock or not stock["qty"]: raise ValueError("Stock has changed. Recheck the listing.")
            if d["relation"]!="conditional": return finish(t,r,"confirmed",now,d)
            t.send(r["channel"],r["requester"],
                   f"#{r['id']} · {h['name']} offers {d['item']} for {r['code']}. {d['reason']} Accept only as a lead for inspection.",
                   [["Accept lead","accept:"+did],["Reject","reject:"+did]],r["id"])
            action="review"
        t.run("UPDATE dispatches SET state=?,replied=? WHERE id=?",(action,None if action=="failed" else now,did))
    else: raise ValueError("Unsupported action")
    t.event(r["id"],d["business"]+" "+action)
    return advance(t,r,now)

def respond(*args):
    with tx(True) as t: return respond_in(t,*args)

def cancel_in(t,rid,actor):
    r=get(t,rid,True)
    if r["requester"]!=actor: raise ValueError("Private request")
    return finish(t,r,"cancelled",time.time())
