"""Meta Cloud API adapter for opted-in test chats inside the messaging window."""
import hashlib,hmac,re
from urllib.parse import urlsplit
import httpx
from app.config import env

def authorized(raw,signature):
    key=env("WA_APP_SECRET","")
    expected="sha256="+hmac.new(key.encode(),raw,hashlib.sha256).hexdigest()
    return bool(key) and hmac.compare_digest(expected.encode(),signature.encode())

def parse(update):
    events=[]
    for entry in update.get("entry",[]):
        for change in entry.get("changes",[]):
            val=change.get("value",{})
            if val.get("metadata",{}).get("phone_number_id")!=env("WA_PHONE_ID"): continue
            for m in val.get("messages",[]):
                kind=m["type"]
                item=m.get(kind,{})
                e={"id":m["id"],"owner":m["from"],"text":item.get("body",item.get("caption",""))}
                if kind=="interactive": e.update(action=item.get("button_reply",{}).get("id",""))
                elif kind in ("image","audio"): e.update(media=item["id"],voice=kind=="audio")
                elif kind=="location": e.update(location=[item["latitude"],item["longitude"]])
                elif kind!="text": continue
                events.append(e)
    return events

def endpoint(resource):
    version=env("WA_GRAPH_VERSION","")
    if not re.fullmatch(r"v[0-9]+[.][0-9]+",version): raise ValueError("Set WA_GRAPH_VERSION")
    return f"https://graph.facebook.com/{version}/{resource}"

def headers():
    return {"Authorization":"Bearer "+env("WA_ACCESS_TOKEN","")}

def download(media):
    if not str(media).isdigit(): raise ValueError("Invalid media ID")
    meta=httpx.get(endpoint(media),headers=headers(),timeout=15).json()
    url=meta["url"]
    host=urlsplit(url)
    if host.scheme!="https" or not (host.hostname or "").endswith((".facebook.com",".fbcdn.net",".fbsbx.com")):
        raise ValueError("Unexpected media host")
    if meta.get("file_size",0)>8000000: raise ValueError("Too large")
    data=httpx.get(url,headers=headers(),timeout=20)
    if data.status_code!=200 or len(data.content)>8000000: raise ValueError("Media unavailable")
    return data.content

def send(target,body,buttons):
    req={"messaging_product":"whatsapp","to":target}
    if not buttons:
        req.update(type="text",text={"body":body})
    else:
        replies=[{"type":"reply","reply":{"id":data,"title":title[:20]}} for title,data in buttons[:3]]
        req.update(type="interactive",interactive={"type":"button","body":{"text":body[:1024]},
                   "action":{"buttons":replies}})
    res=httpx.post(endpoint(env("WA_PHONE_ID","")+"/messages"),headers=headers(),json=req,timeout=20)
    if not res.is_success or not res.json().get("messages"): raise RuntimeError("Meta rejected the message")
