"""Telegram Bot API. Poll or webhook, never both."""
import hmac
import httpx
from app.config import env

def authorized(secret):
    token=env("TELEGRAM_SECRET","")
    return len(token)>=20 and hmac.compare_digest(token.encode(),secret.encode())

def call(method,**payload):
    key=env("TELEGRAM_BOT_TOKEN","")
    if not key: raise RuntimeError("Missing Telegram token")
    res=httpx.post(f"https://api.telegram.org/bot{key}/{method}",json=payload,timeout=20)
    if res.status_code!=200 or not res.json().get("ok"):
        raise RuntimeError("Telegram API rejected the request")
    return res.json()["result"]

def parse(update):
    q=update.get("callback_query") or {}
    m=q.get("message") or update.get("message") or {}
    chat=m.get("chat",{})
    user=(q or m).get("from",{})
    if chat.get("type")!="private" or chat.get("id")!=user.get("id") or not user.get("id"):
        return []
    event={"id":str(update["update_id"]),"owner":str(user["id"]),"text":m.get("text",m.get("caption",""))}
    if q:
        event.update(action=q.get("data",""),ack=q["id"])
    elif m.get("photo"):
        event.update(media=m["photo"][-1]["file_id"],voice=False)
    elif m.get("voice"):
        if m["voice"].get("duration",0)>30: return [dict(event,text="/shorter")]
        event.update(media=m["voice"]["file_id"],voice=True)
    elif m.get("location"):
        event.update(location=[m["location"]["latitude"],m["location"]["longitude"]])
    return [event]

def download(media):
    info=call("getFile",file_id=media)
    if info.get("file_size",0)>8000000: raise ValueError("File too large")
    url="https://api.telegram.org/file/bot"+env("TELEGRAM_BOT_TOKEN")+"/"+info["file_path"]
    res=httpx.get(url,timeout=20)
    if res.status_code!=200 or len(res.content)>8000000: raise ValueError("File unavailable")
    return res.content

def send(target,body,buttons):
    payload={"chat_id":target,"text":body,"link_preview_options":{"is_disabled":True}}
    if buttons:
        payload["reply_markup"]={"inline_keyboard":[[{"text":title,"callback_data":data}] for title,data in buttons]}
    call("sendMessage",**payload)

def poll(offset):
    return call("getUpdates",offset=offset,timeout=8,allowed_updates=["message","callback_query"])
