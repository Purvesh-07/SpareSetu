import math,time
from app import config
from app.db.models import tx,uid
from app.sentinel.rules import evaluate
from app.dispatch.broadcaster import create_in

def record(machine,rms,kurtosis):
    if not all(math.isfinite(x) and x>=0 for x in (rms,kurtosis)): raise ValueError("Invalid feature")
    with tx(True) as t:
        m=t.one("SELECT * FROM machines WHERE id=?",(machine,),lock=True)
        if not m: raise ValueError("Unregistered machine")
        hist=t.all("SELECT rms FROM sensor_events WHERE machine=? ORDER BY at_time DESC LIMIT 32",(machine,))
        state=evaluate([r["rms"] for r in reversed(hist)],rms)
        now=time.time()
        rid=None
        owner="engineer" if config.DEMO else config.env("SENSOR_OWNER","")
        if state["alert"] and owner and now-(m["last_alert"] or 0)>900:
            rid=create_in(t,owner,m["code"],"line down")
            t.run("UPDATE machines SET last_alert=? WHERE id=?",(now,machine))
            t.event(rid,"sensor deviation "+machine)
        t.run("INSERT INTO sensor_events VALUES(?,?,?,?,?,?,?)",(uid(),machine,now,rms,kurtosis,int(state["alert"]),rid))
    return dict(state,rid=rid)
