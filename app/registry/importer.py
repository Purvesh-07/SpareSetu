"""Validate a full stock batch before saving. Addresses are managed separately."""
import csv, io, re, time, zipfile
from app.knowledge.catalogue import resolve
from app.matching.geo import point
from app import config
from app.db.models import tx

COLUMNS="id name area lat lon contact code qty".split()

def validate(rows):
    seen=set()
    owners={}
    cleaned=[]
    for n,r in enumerate(rows,2):
        if n>501: raise ValueError("Maximum 500 rows")
        d={k:str(r.get(k) if r.get(k) is not None else "").strip() for k in COLUMNS}
        if any(not v or len(v)>90 or any(ord(c)<32 for c in v) for v in d.values()):
            raise ValueError(f"Row {n} has missing or invalid fields")
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,24}",d["id"]):
            raise ValueError(f"Row {n} has invalid holder ID")
        d["code"]=resolve(d["code"])
        if not d["code"] or not re.fullmatch(r"\d{1,6}",d["qty"]):
            raise ValueError(f"Row {n} needs a catalogue code and whole quantity")
        d["qty"]=int(d["qty"])
        d["lat"],d["lon"]=point(d["lat"],d["lon"])
        k=(d["id"],d["code"])
        profile=tuple(d[c] for c in COLUMNS[1:6])
        if k in seen or owners.setdefault(d["id"],profile)!=profile:
            raise ValueError(f"Duplicate or inconsistent holder on row {n}")
        seen.add(k)
        cleaned.append(d)
    if not cleaned: raise ValueError("No inventory rows")
    return cleaned

def parse_file(name,raw):
    if len(raw)>2_000_000: raise ValueError("Use a file under 2 MB")
    if name.lower().endswith(".csv"):
        return validate(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))))
    if not name.lower().endswith(".xlsx"): raise ValueError("Use CSV or XLSX")
    from openpyxl import load_workbook
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if sum(f.file_size for f in z.infolist())>16000000: raise ValueError("Workbook too large")
    book=load_workbook(io.BytesIO(raw),read_only=True,data_only=False)
    try:
        rows=book.active.iter_rows(values_only=True,max_col=8,max_row=502)
        header=next(rows,())
        if list(header)!=COLUMNS: raise ValueError("Use the sample column order")
        return validate(dict(zip(header,row)) for row in rows if any(x is not None for x in row))
    finally:
        book.close()

def save(t,rows,source):
    rows=validate(rows)
    for r in rows:
        t.run("""INSERT INTO businesses(id,name,area,lat,lon,contact,channel,address,verified)
            VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET
            name=excluded.name,area=excluded.area,lat=excluded.lat,lon=excluded.lon,contact=excluded.contact""",
            (*[r[k] for k in COLUMNS[:6]],config.CHANNEL,r["id"] if config.DEMO else None,int(config.DEMO)))
        t.run("""INSERT INTO stock_items VALUES(?,?,?,?,?) ON CONFLICT(business,code)
            DO UPDATE SET qty=excluded.qty,source=excluded.source,updated=excluded.updated""",
            (r["id"],r["code"],r["qty"],source,time.time()))
    return len(rows)

def link(business,address):
    if config.DEMO or not re.fullmatch(r"[1-9]\d{3,18}",address):
        raise ValueError("Link a live private chat using its numeric ID")
    with tx(True) as t:
        if t.one("SELECT id FROM businesses WHERE address=?",(address,)):
            raise ValueError("Account already in use")
        if t.run("UPDATE businesses SET address=?,verified=1 WHERE id=? AND address IS NULL",
                 (address,business)).rowcount!=1:
            raise ValueError("Unknown or already linked holder")
