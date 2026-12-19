import time
from app.db.models import tx
from app.dispatch.broadcaster import get,advance
from app.dispatch.lock import finish

def tick(now=None):
    now=now or time.time()
    with tx(True) as t:
        for job in t.all("SELECT id FROM requests WHERE status='pending' ORDER BY id"):
            r=get(t,job["id"],True)
            if r["status"]!="pending": continue
            if now>=r["ends"]:
                finish(t,r,"expired",now)
            elif not r["widened"] and now>=r["ends"]-(280 if r["urgency"]=="line down" else 840):
                advance(t,r,now,True)
        t.run("DELETE FROM sessions WHERE expires<?",(now,))
        t.run("DELETE FROM inbox WHERE at_time<?",(now-7*86400,))
