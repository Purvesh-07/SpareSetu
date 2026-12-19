from math import exp
from app.config import RADIUS,env
from app.knowledge.equivalence import compare
from app.registry.freshness import freshness
from app.matching.geo import distance

def score(relation,km,response,fresh,trust):
    quality={"exact":1.0,"conditional":0.4,"inquiry":0.2}[relation]
    return round(100*(.35*quality+.25*exp(-km/5)+.15*response+.15*fresh+.10*trust),3)

def rank(t,request,now):
    geo=""
    args=[request["code"],request["channel"],request["requester"]]
    if t.pg and env("USE_POSTGIS")=="1":
        geo=""" AND ST_DWithin(ST_SetSRID(ST_MakePoint(b.lon,b.lat),4326)::geography,
                   ST_SetSRID(ST_MakePoint(?,?),4326)::geography,?)"""
        args.extend([request["lon"],request["lat"],RADIUS*1000])
    rows=t.all("""SELECT b.*,s.code,s.qty,s.updated FROM businesses b
        JOIN stock_items s ON s.business=b.id JOIN parts p ON p.code=s.code
        WHERE p.category=(SELECT category FROM parts WHERE code=?) AND b.verified=1
        AND b.channel=? AND b.address IS NOT NULL AND b.address<>?"""+geo,args)
    history={r["business"]:r for r in t.all("""SELECT business,COUNT(*) AS n,COUNT(replied) AS answered
        FROM dispatches WHERE replied IS NOT NULL OR state='expired' GROUP BY business""")}
    best={}
    for r in rows:
        km=distance((request["lat"],request["lon"]),(r["lat"],r["lon"]))
        if km>RADIUS: continue
        rel=compare(request["code"],r["code"])
        if not rel or not r["qty"]:
            if r["code"]==request["code"] and not r["qty"]: continue
            rel=("inquiry","Category holder only. Ask for the exact requested code. Stock unknown.")
        kind,reason=rel
        item=r["code"] if kind=="conditional" else request["code"]
        h=history.get(r["id"],{"answered":0,"n":0})
        rate=(1+h["answered"])/(2+h["n"])
        fresh=freshness(r["updated"],now) if kind!="inquiry" else 0
        value=score(kind,km,rate,fresh,r["trust"])
        key=(["exact","conditional","inquiry"].index(kind),-value,r["id"])
        d=dict(r,item=item,relation=kind,km=round(km,2),score=value,
               reason=f"{reason} Distance {km:.1f} km. Reply estimate {rate:.0%}. Freshness {fresh:.0%}.")
        if r["id"] not in best or key<best[r["id"]][0]:
            best[r["id"]]=(key,d)
    return [r for _,r in sorted(best.values(),key=lambda x:x[0])][:5]
