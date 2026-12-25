"""Physical storeroom register, independent of the supplier catalogue and channels."""
import json
import time
from app.db.models import tx, uid
from app.knowledge.catalogue import resolve

LIMITS = dict(code=64, description=160, room=48, rack=32, shelf=32, bin=32, operator=60)
LOCATION = ("room", "rack", "shelf", "bin")


def text(value, limit=64):
    if not isinstance(value, str) or len(value) > limit or not value.isprintable():
        raise ValueError("Use plain text within the field length limits.")
    return " ".join(value.split())


def canonical(code):
    code = text(code).upper()
    return resolve(code) or code


def clean(data):
    fields = {k: text(data.get(k, ""), limit) for k, limit in LIMITS.items()}
    for k in (*LOCATION, "operator"):
        if not fields[k]:
            raise ValueError("Enter the " + k + ".")
    fields["code"] = canonical(fields["code"])
    if not fields["code"] and not fields["description"]:
        raise ValueError("Record a marking or describe the unidentified part.")
    verified, qty = data.get("verified", False), data.get("qty")
    if type(verified) is not bool or (verified and not fields["code"]):
        raise ValueError("A physical check requires a complete part code.")
    if type(qty) is not int or not 0 <= qty <= 999999:
        raise ValueError("Enter a whole count between 0 and 999999.")
    fields.update(verified=verified, qty=qty)
    return fields


def public(row):
    return {**{k: row[k] for k in (*LIMITS, "id", "revision", "updated", "qty")},
            "verified": bool(row["verified"])}


def listing(q="", exact=False):
    """Descriptive searches may return clues. Exact searches only return checked stock."""
    query = text(q, 160)
    label = canonical(query) if len(query) <= 64 else ""
    with tx() as t:
        if exact:
            rows = t.all("SELECT * FROM store_bins WHERE code=? AND verified=1 AND qty>0", (label,))
        else:
            rows = t.all("SELECT * FROM store_bins ORDER BY room,rack,shelf,bin,code")
    def matches(r):
        path = " ".join(k+" "+r[k] for k in LOCATION)
        haystack = (" ".join(r[k] for k in (*LIMITS, "id"))+" "+path).casefold()
        return (bool(label) and label == r["code"]) or all(w in haystack for w in query.casefold().split())
    return [public(r) for r in rows if exact or matches(r)]


def history(entry_id):
    with tx() as t:
        return [dict(json.loads(r["snapshot"]), action=r["action"]) for r in t.all(
            "SELECT * FROM store_changes WHERE entry_id=? ORDER BY revision DESC", (entry_id,))]


def record(data):
    """One record per marking and bin. A move replaces the location of the entire counted lot."""
    entry_id = text(data.get("id", ""), 32)
    revision = data.get("revision", 0)
    action = data.get("action", "count")
    if type(revision) is not int or action not in ("count", "issue"):
        raise ValueError("Invalid revision or action.")
    with tx(True) as t:
        before = t.one("SELECT * FROM store_bins WHERE id=?", (entry_id,), lock=True) if entry_id else None
        if (entry_id and not before) or revision != (before["revision"] if before else 0):
            raise ValueError("The record changed. Refresh and check the latest count.")
        if action == "issue":
            if not before or not before["verified"] or before["qty"] < 1:
                raise ValueError("Only checked stock with a positive count can be issued.")
            fields = clean({**public(before), "operator": data.get("operator"), "qty": before["qty"] - 1})
        else:
            fields = clean(data)
        ident = json.dumps([fields[k].upper() for k in LOCATION] +
                           [fields["code"] or "?" + fields["description"].upper()])
        entry_id = entry_id or uid()
        row = dict(fields, id=entry_id, revision=revision + 1, updated=time.time())
        db = dict(row, verified=int(row["verified"]), identity_key=ident)
        try:
            if before:
                cols = [k for k in db if k != "id"]
                t.run("UPDATE store_bins SET " + ",".join(k+"=?" for k in cols) + " WHERE id=?",
                      [db[k] for k in cols]+[entry_id])
            else:
                t.run("INSERT INTO store_bins ("+",".join(db)+") VALUES ("+
                      ",".join("?" for _ in db)+")", db.values())
        except Exception as exc:
            if "unique" in str(exc).lower() or getattr(exc, "sqlstate", None) == "23505":
                raise ValueError("This item already has a count in this bin. Edit that record instead.") from exc
            raise
        if before and any(before[k] != row[k] for k in LOCATION):
            action = "move"
        t.run("INSERT INTO store_changes VALUES(?,?,?,?)",
              (entry_id, row["revision"], action, json.dumps(row, ensure_ascii=False)))
        return row
