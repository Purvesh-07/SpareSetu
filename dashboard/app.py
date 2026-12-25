"""Run from the repository root with python -m streamlit run dashboard/app.py."""
import base64, csv, io, sys, time, hmac, hashlib
from pathlib import Path
from datetime import datetime,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import httpx
import streamlit as st
from app import config
from app.registry.importer import COLUMNS
from app.knowledge.catalogue import CATALOGUE,resolve
from dashboard import storeroom

st.set_page_config(page_title="SpareSetu | Control desk",page_icon="⚙",layout="wide")

def api(path,data=None,**params):
    try:
        r=httpx.request("GET" if data is None else "POST",config.API+path,
            headers={"X-Admin-Key":config.ADMIN},json=data,params=params,timeout=100)
        if r.status_code>=400:
            st.error(str(r.json().get("detail","Request failed")))
            st.stop()
        return r.json()
    except httpx.HTTPError:
        st.error("Cannot reach the API. Start Uvicorn first and verify API_URL in .env.")
        st.stop()

def encoded(data):
    return base64.b64encode(data).decode()

def elapsed(j):
    seconds=int(max(0,(j["closed"] or time.time())-j["created"]))
    return f"{seconds//60:02d}:{seconds%60:02d}"

health=api("/health")
demo=health["mode"]=="demo"
if not demo and not st.session_state.get("signed_in"):
    st.title("Operator sign-in")
    secret=st.text_input("Local admin key",type="password")
    if st.button("Sign in"):
        if secret and hmac.compare_digest(secret.encode(),config.ADMIN.encode()):
            st.session_state.signed_in=True
            st.rerun()
        st.error("Check the key in your private .env file.")
    st.stop()

with st.sidebar:
    st.title("SpareSetu")
    st.caption("NAGPUR  /  MAINTENANCE")
    page=st.radio("Workspace",["Live requests","Storeroom","Map","Stock registry","Performance"])
    if demo:
        st.info("Practice mode · Simulated stock and locations. No supplier messages.")
    else:
        st.success("Live · "+health["channel"])
        if st.button("Sign out"):
            st.session_state.clear()
            st.rerun()

def metrics(m):
    for col,label,n in zip(st.columns(4),["Open","Confirmed","Match rate","Median match time"],
        [m["pending"],m["confirmed"],"—" if m["hit_rate_pct"] is None else f"{m['hit_rate_pct']}%",
         "—" if m["median_minutes"] is None else f"{m['median_minutes']:.2f} min"]):
        col.metric(label,n)

def act(d,action):
    api("/dispatches/"+d["id"]+"/reply",{"action":action})
    st.rerun()

@st.fragment(run_every="3s")
def board():
    data=api("/board")
    local = {}
    if any(j["status"]=="pending" for j in data["jobs"]):
        for entry in api("/storeroom").get("items", []):
            if entry["verified"] and entry["qty"]:
                local.setdefault(entry["code"], []).append(entry)
    metrics(data["metrics"])
    if data["failed"]: st.warning(f"{data['failed']} outbound messages failed or are still sending. Check channel access.")
    st.caption("Latest 30 requests · time from intake to match or closure · estimated straight-line distances")
    if not data["jobs"]: st.info("No requests yet. Start with the sample bearing code." if demo else "Waiting for requests from chat.")
    for j in data["jobs"]:
        with st.container(border=True):
            a,b,c=st.columns([5,2,2])
            a.subheader(j["code"]+"  ·  "+j["status"].replace("_"," ").title())
            a.caption("#"+j["id"])
            b.metric("Elapsed",elapsed(j))
            c.write(j["urgency"].upper())
            if j["status"]=="pending" and j["code"] in local:
                st.info("Internal stock recorded. Check the shelf before collecting from a supplier.")
                for entry in local[j["code"]]:
                    st.text(f"{storeroom.location(entry)} · Qty {entry['qty']} · {storeroom.timestamp(entry)}")
            if j.get("match"):
                m=j["match"]
                st.success(f"{m['name']} · {m['area']} · {m['contact']} · offered {j['offered']}")
                st.link_button("Open pickup coordinates",m["map"])
                if j["offered"]!=j["code"]: st.warning("Alternative lead. The engineer must verify suitability before installation.")
            for d in j["dispatches"]:
                a,b=st.columns([5,3])
                a.write(f"**{d['name']}** · {d['item']} · {d['score']:.1f}/100 · {d['state']}")
                a.caption(d["reason"])
                if demo and j["status"]=="pending" and d["state"] in ("waiting","review"):
                    x,y=b.columns(2)
                    review=d["state"]=="review"
                    yes="Accept lead" if review else ("Offer" if d["relation"]=="conditional" else "Yes")
                    if x.button(yes,key="y"+d["id"]): act(d,"accept" if review else "yes")
                    if y.button("Reject" if review else "No",key="n"+d["id"]): act(d,"reject" if review else "no")
            if demo and j["status"]=="pending" and st.button("Cancel request",key=j["id"]):
                api("/requests/"+j["id"]+"/cancel",{})
                st.rerun()

def intake():
    with st.expander("Read a label or a voice note"):
        media=st.file_uploader("Printed label or short OGG clip",type=["jpg","jpeg","png","ogg"])
        cloud=st.checkbox("Send this demo media to Google Gemini. Unpaid media may be reviewed. Use JPEG or OGG only.")
        if media and st.button("Read media"):
            r=api("/read",{"base64":encoded(media.getvalue()),"cloud":cloud,
                "kind":"voice" if media.name.lower().endswith(".ogg") else "photo"})
            st.write(r["method"],r["category"],r["readability"])
            st.session_state.code=r["candidates"][0] if len(r["candidates"])==1 else ""
            if not st.session_state.code: st.warning(r.get("hint") or "No unique match. Check the label and enter the code yourself.")
    a,b,c=st.columns([4,3,2])
    st.session_state.setdefault("code","6205-2RS")
    code=a.text_input("Part number",key="code")
    urgency=b.selectbox("Urgency",["line down","normal"])
    with c.expander("Search origin"):
        lat=st.number_input("Latitude",-90.,90.,config.ORIGIN[0],format="%.5f")
        lon=st.number_input("Longitude",-180.,180.,config.ORIGIN[1],format="%.5f")
    canonical=resolve(code)
    storeroom.prompt(api,code)
    if not canonical:
        result=api("/parts/search",q=code)
        choices=result.get("semantic_hints",[])+result["matches"]
        st.caption("Check your code. Search hints only: "+", ".join(dict.fromkeys(r["code"] for r in choices[:5])))
    if st.button("Confirm and send practice request",disabled=not canonical,type="primary"):
        api("/requests",{"code":code,"urgency":urgency,"origin":[lat,lon]})
        st.rerun()

def registry():
    stock=api("/board")["stock"]
    for r in stock:
        r["updated"]=datetime.fromtimestamp(r["updated"],timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    st.dataframe(stock,hide_index=True,use_container_width=True)
    st.download_button("Download example CSV",(config.ROOT/"data/demo_stock/additional.csv").read_bytes(),"example.csv")
    source=st.radio("Inventory source",["file","manual","ledger","voice"],horizontal=True)
    raw=None
    name="stock.csv"
    if source=="file":
        f=st.file_uploader("Choose CSV or XLSX",type=["csv","xlsx"])
        if f: raw,name=f.getvalue(),f.name
    else:
        rows=[{"code":"A-42","qty":1}]
        key=source
        if source!="manual":
            f=st.file_uploader("Two-column printed ledger or local voice note",type=["jpg","png","jpeg"] if source=="ledger" else ["ogg"])
            if not f: return
            key=source+hashlib.sha256(f.getvalue()).hexdigest()
            if st.button("Read draft locally"):
                info=api("/read",{"kind":source,"base64":encoded(f.getvalue())})
                st.session_state[key]=info.get("rows") if source=="ledger" else [{"code":x,"qty":0} for x in info["candidates"]]
            if not st.session_state.get(key):
                st.caption("No draft yet. For voice, say the code clearly and enter the quantity manually.")
                return
            rows=st.session_state[key]
        st.caption("Verify all codes and quantities. Use one consistent profile per holder. Reusing an ID updates its profile.")
        a,b,c=st.columns(3)
        profile=[a.text_input("Holder ID"),b.text_input("Holder name"),c.text_input("Area"),
                 a.number_input("Latitude",-90.,90.,config.ORIGIN[0],format="%.5f"),
                 b.number_input("Longitude",-180.,180.,config.ORIGIN[1],format="%.5f"),c.text_input("Approved contact")]
        edit=st.data_editor(rows,num_rows="dynamic",key="editor"+key)
        out=io.StringIO()
        writer=csv.writer(out)
        writer.writerow(COLUMNS)
        for r in edit: writer.writerow(profile+[r.get("code"),r.get("qty")])
        raw=out.getvalue().encode()
    if raw:
        payload={"base64":encoded(raw),"source":source,"name":name}
        digest=hashlib.sha256(raw).hexdigest()
        if st.button("Validate and preview"):
            st.session_state.preview=(digest,api("/registry/import",payload)["preview"])
        preview=st.session_state.get("preview")
        if preview and preview[0]==digest:
            st.dataframe(preview[1],hide_index=True)
            if st.button("Save reviewed stock",type="primary"):
                api("/registry/import",dict(payload,commit=True))
                del st.session_state.preview
                st.rerun()
    if not demo:
        with st.form("link"):
            st.write("Link an independently verified supplier with consent.")
            holder=st.text_input("Existing holder ID")
            address=st.text_input("Numeric ID from /id")
            if st.form_submit_button("Link account"):
                api("/registry/link",{"id":holder,"address":address})
                st.rerun()

st.title(page)
if page=="Live requests":
    if demo: intake()
    else: st.caption("Use private chat for new requests and supplier replies.")
    board()
elif page=="Storeroom": storeroom.show(api)
elif page=="Stock registry": registry()
elif page=="Map":
    data=api("/board")
    jobs={j["id"]:j for j in data["jobs"]}
    selected=st.selectbox("Request",list(jobs)) if jobs else None
    st.caption("Blue = origin, green = selected, orange = candidate. Map tiles require connectivity. Only use approved coordinates.")
    pins=[]
    if selected:
        j=jobs[selected]
        pins.append(dict(name="Origin",lat=j["lat"],lon=j["lon"],color="#2463EB"))
        for d in j["dispatches"]:
            pins.append(dict(name=d["name"],lat=d["lat"],lon=d["lon"],color="#008761" if d["state"]=="won" else "#EA852D"))
    else:
        pins=list({d["id"]:dict(name=d["name"],lat=d["lat"],lon=d["lon"],color="#EA852D") for d in data["stock"]}.values())
    if pins:
        st.map(pins,latitude="lat",longitude="lon",color="color",size=85)
        st.dataframe(pins,hide_index=True)
    else: st.info("Import supplier stock to populate the map.")
else:
    data=api("/board")
    metrics(data["metrics"])
    st.caption("All requests, including open and cancelled, form the match-rate denominator. Median uses confirmed leads only.")
    st.write("Total requests",data["metrics"]["requests"])
    st.subheader("Recent activity")
    for row in data["events"]:
        row["at_time"]=datetime.fromtimestamp(row["at_time"],timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    st.dataframe(data["events"],hide_index=True,use_container_width=True)
