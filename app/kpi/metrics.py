from statistics import median
from app.db.models import tx
from app.matching.geo import maps

def summary(rows):
    times=[max(0,r["locked"]-r["created"]) for r in rows if r["locked"] is not None]
    return {"requests":len(rows),"confirmed":len(times),
            "pending":sum(r["status"]=="pending" for r in rows),
            "hit_rate_pct":round(100*len(times)/len(rows),1) if rows else None,
            "median_minutes":round(median(times)/60,3) if times else None}

def detail(t,rid):
    row=t.one("SELECT * FROM requests WHERE id=?",(rid,))
    if not row: raise ValueError("Unknown request")
    row.pop("requester")
    row["dispatches"]=t.all("""SELECT d.id,d.business,b.name,b.lat,b.lon,d.item,d.relation,d.reason,d.score,d.km,d.state
         FROM dispatches d JOIN businesses b ON d.business=b.id WHERE d.rid=?
         ORDER BY CASE d.relation WHEN 'exact' THEN 0 WHEN 'conditional' THEN 1 ELSE 2 END,d.score DESC""",(rid,))
    if row["winner"]:
        h=t.one("SELECT name,contact,area,lat,lon FROM businesses WHERE id=?",(row["winner"],))
        row["match"]=dict(h,map=maps(h["lat"],h["lon"]))
    return row

def snapshot():
    with tx() as t:
        rows=t.all("SELECT id,created,locked,status FROM requests ORDER BY created DESC")
        return dict(metrics=summary(rows),jobs=[detail(t,r["id"]) for r in rows[:30]],
            stock=t.all("""SELECT b.id,b.name,b.area,b.lat,b.lon,b.verified,s.code,s.qty,s.source,s.updated
                 FROM businesses b JOIN stock_items s ON b.id=s.business ORDER BY b.name,s.code"""),
            events=t.all("SELECT rid,at_time,event FROM events ORDER BY at_time DESC LIMIT 50"),
            failed=t.one("SELECT count(*) AS n FROM outbox WHERE state IN ('failed','sending')")["n"])
