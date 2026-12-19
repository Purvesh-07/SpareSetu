"""Live local HTTP smoke test. Creates one practice request and simulated response."""
import httpx
from app import config

def smoke():
    with httpx.Client(base_url="http://127.0.0.1:8000",timeout=10,trust_env=False) as client:
        if client.get("/health").json().get("mode")!="demo":
            raise SystemExit("The smoke test is only for the local practice API.")
        assert client.get("/board").status_code==403
        client.headers.update({"X-Admin-Key":config.ADMIN})
        resp=client.post("/requests",json={"code":"6205-2RS","urgency":"line down"})
        resp.raise_for_status()
        rid=resp.json()["id"]
        req=client.get("/requests/"+rid).json()
        candidates=[d for d in req["dispatches"] if d["state"]=="waiting" and d["relation"]=="exact"]
        if len(candidates)<2:
            raise SystemExit("This check needs the original demo stock and default search origin.")
        for i,d in enumerate(candidates[:2]):
            res=client.post("/dispatches/"+d["id"]+"/reply",json={"action":"yes"})
            if i==0: assert res.json()["status"]=="confirmed"
            else: assert res.status_code==400
        print("PASS. Late confirmation blocked. Request",rid)
if __name__=="__main__": smoke()
