"""Transactional first-confirmation lock. Call inside a write transaction."""
from app.matching.geo import maps

def finish(t,r,status,now,d=None):
    holder=d["business"] if d else None
    item=d["item"] if d else None
    changed=t.run("""UPDATE requests SET status=?,winner=?,offered=?,locked=?,closed=?
         WHERE id=? AND status='pending'""",
         (status,holder,item,now if d else None,now,r["id"]))
    if changed.rowcount!=1:
        raise ValueError("Request already closed")
    pending=t.all("SELECT * FROM dispatches WHERE rid=? AND state IN ('waiting','review')",(r["id"],))
    t.run("""UPDATE dispatches SET state=? WHERE rid=? AND state IN ('waiting','review','queued')""",
          ("expired" if status=="expired" else "closed",r["id"]))
    if d:
        t.run("UPDATE dispatches SET state='won',replied=COALESCE(replied,?) WHERE id=?",(now,d["id"]))
    t.event(r["id"],status)
    msg=f"#{r['id']} · {r['code']} · {status}"
    if d:
        h=t.one("SELECT * FROM businesses WHERE id=?",(holder,))
        msg+=(f"\nOffered {item} ({d['relation']}) · {h['name']} · {h['area']}\n"
              f"{d['km']} km straight line · {h['contact']}\n{maps(h['lat'],h['lon'])}\n"
              f"Time to match {(now-r['created'])/60:.2f} min. Verify the actual part and suitability before handover.")
    t.send(r["channel"],r["requester"],msg,rid=r["id"])
    for x in pending:
        if x["sent"] is not None:
            info="Your offer was selected for inspection." if holder==x["business"] else "This request is closed."
            t.send(r["channel"],x["target"],f"#{r['id']} {info}",rid=r["id"])
    return status
