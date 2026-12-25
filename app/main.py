"""Single-process API and background workers."""
import asyncio, base64, hmac, json, logging, tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Header, Request, BackgroundTasks
from fastapi.responses import PlainTextResponse, JSONResponse
from app import config as cfg
from app.channels import base,telegram,whatsapp
from app.db.models import tx,setup
from app.dispatch import broadcaster as dispatch
from app.dispatch.timers import tick
from app.kpi.metrics import snapshot,detail
from app.knowledge.catalogue import search
from app.knowledge.equivalence import alternatives
from app.registry.importer import parse_file,save,link
from app.registry.ledger_ocr import read_ledger
from app.registry import storeroom
from app.understanding.schema import inspect
from app.sentinel.ingest import record

log=logging.getLogger("uvicorn.error")
polling=cfg.CHANNEL=="telegram" and cfg.env("TELEGRAM_POLL","1")=="1"

async def work():
    while True:
        try:
            await asyncio.to_thread(tick)
            if not cfg.DEMO: await asyncio.to_thread(base.drain)
        except Exception as exc:
            log.error("Dispatch worker error: %s",type(exc).__name__)
        await asyncio.sleep(2)

async def poll():
    offset=0
    while True:
        try:
            for update in await asyncio.to_thread(telegram.poll,offset):
                for event in telegram.parse(update):
                    await asyncio.to_thread(base.receive,event)
                offset=update["update_id"]+1
        except Exception as exc:
            log.error("Telegram error: %s. Check token, network and competing pollers.",type(exc).__name__)
            await asyncio.sleep(5)

@asynccontextmanager
async def lifespan(app):
    cfg.require_secrets()
    if not cfg.DEMO:
        needed=["TELEGRAM_BOT_TOKEN"] if cfg.CHANNEL=="telegram" else [
            "WA_PHONE_ID","WA_APP_SECRET","WA_ACCESS_TOKEN","WA_VERIFY_TOKEN","WA_GRAPH_VERSION"]
        if cfg.CHANNEL=="telegram" and not polling: needed.append("TELEGRAM_SECRET")
        for name in needed:
            if not cfg.env(name): raise RuntimeError("Missing "+name)
    setup()
    tasks=[asyncio.create_task(work())]
    if polling: tasks.append(asyncio.create_task(poll()))
    try: yield
    finally:
        for task in tasks: task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)

app=FastAPI(title="SpareSetu",lifespan=lifespan)

def guard(key,expected):
    if not expected or not hmac.compare_digest(key.encode(),expected.encode()):
        raise HTTPException(403,"Access denied")

def admin(x_admin_key:str=Header(default="")):
    guard(x_admin_key,cfg.ADMIN)

private=[Depends(admin)]

@app.exception_handler(ValueError)
async def bad_input(request,exc):
    return JSONResponse(status_code=400,content={"detail":str(exc)[:200]})

@app.get("/health")
def health():
    return {"ok":True,"mode":cfg.MODE,"channel":cfg.CHANNEL}

@app.get("/board",dependencies=private)
def board(): return snapshot()

@app.get("/storeroom", dependencies=private)
def store_list(q: str = "", exact: bool = False):
    return {"items": storeroom.listing(q, exact)}

@app.post("/storeroom", dependencies=private)
def store_count(data: dict):
    return storeroom.record(data)

@app.get("/storeroom/{entry_id}/history", dependencies=private)
def store_history(entry_id: str):
    return {"changes": storeroom.history(entry_id)}

@app.get("/kpi",dependencies=private)
def kpi(): return snapshot()["metrics"]

@app.get("/parts/search",dependencies=private)
def parts(q:str):
    result={"matches":search(q),"review":alternatives(q)}
    if cfg.env("USE_VECTOR")=="1" and q.strip() and not any(m["exact"] for m in result["matches"]):
        from app.knowledge.semantic import hints
        result["semantic_hints"]=hints(q[:160])
    return result

def demo_only():
    if not cfg.DEMO: raise HTTPException(403,"Reply through a linked chat in live mode.")

@app.post("/requests",dependencies=private)
def new(data:dict):
    demo_only()
    rid=dispatch.create("engineer",data.get("code",""),data.get("urgency","normal"),data.get("origin"))
    return {"id":rid}

@app.get("/requests/{rid}",dependencies=private)
def request_info(rid:str):
    with tx() as t: return detail(t,rid)

@app.post("/requests/{rid}/cancel",dependencies=private)
def cancel(rid:str):
    demo_only()
    with tx(True) as t: return {"status":dispatch.cancel_in(t,rid,"engineer")}

@app.post("/dispatches/{did}/reply",dependencies=private)
def reply(did:str,data:dict):
    demo_only()
    action=data.get("action","")
    if action not in {"yes","no","accept","reject"}: raise ValueError("Invalid action")
    with tx(True) as t:
        row=t.one("SELECT target FROM dispatches WHERE id=?",(did,))
        if not row: raise ValueError("Unknown dispatch")
        actor="engineer" if action in ("accept","reject") else row["target"]
        return {"status":dispatch.respond_in(t,did,action,actor)}

def contents(data):
    encoded=data.get("base64","")
    if not encoded or len(encoded)>11000000: raise ValueError("Missing or oversized upload")
    return base64.b64decode(encoded,validate=True)

@app.post("/registry/import",dependencies=private)
def registry(data:dict):
    name=data.get("name","stock.csv")
    try: rows=parse_file(name,contents(data))
    except Exception as exc:
        if isinstance(exc,ValueError): raise
        raise ValueError("Invalid file. Use the CSV header provided.") from None
    if data.get("commit") is not True: return {"preview":rows}
    source=data.get("source","file")
    if source not in ("file","ledger","voice","manual"): raise ValueError("Invalid source")
    with tx(True) as t: return {"count":save(t,rows,source)}

@app.post("/registry/link",dependencies=private)
def register(data:dict):
    link(data.get("id",""),data.get("address",""))
    return {"linked":True}

@app.post("/read",dependencies=private)
def scan(data:dict):
    raw=contents(data)
    kind=data.get("kind","photo")
    if kind not in ("ledger","voice","photo"): raise ValueError("Unsupported media type")
    with tempfile.TemporaryDirectory() as folder:
        path=Path(folder)/("clip.ogg" if kind=="voice" else "picture.jpg")
        path.write_bytes(raw)
        try:
            if kind=="ledger": return {"rows":read_ledger(path)}
            return vars(inspect(path,kind=="voice",data.get("cloud") is True))
        except Exception as exc:
            raise ValueError("Reader unavailable or unsupported file. Check OCR, speech or API settings. "+type(exc).__name__) from None

@app.post("/sentinel/features")
def sentinel(data:dict,x_device_key:str=Header(default="")):
    guard(x_device_key,cfg.DEVICE_KEY)
    return record(data.get("machine",""),float(data.get("rms",-1)),float(data.get("kurtosis",-1)))

@app.post("/webhook/telegram")
async def tg(request:Request,background:BackgroundTasks):
    if cfg.CHANNEL!="telegram" or polling or not telegram.authorized(request.headers.get("x-telegram-bot-api-secret-token","")):
        raise HTTPException(403,"Webhook disabled or secret incorrect")
    for event in telegram.parse(await request.json()):
        background.add_task(base.receive,event)
    return {"ok":True}

@app.get("/webhook/whatsapp")
def challenge(request:Request):
    q=request.query_params
    if cfg.CHANNEL!="whatsapp" or q.get("hub.mode")!="subscribe": raise HTTPException(403)
    guard(q.get("hub.verify_token",""),cfg.env("WA_VERIFY_TOKEN",""))
    return PlainTextResponse(q.get("hub.challenge",""))

@app.post("/webhook/whatsapp")
async def wa(request:Request,background:BackgroundTasks):
    raw=await request.body()
    if cfg.CHANNEL!="whatsapp" or not whatsapp.authorized(raw,request.headers.get("x-hub-signature-256","")):
        raise HTTPException(403)
    for event in whatsapp.parse(json.loads(raw)):
        background.add_task(base.receive,event)
    return {"ok":True}
