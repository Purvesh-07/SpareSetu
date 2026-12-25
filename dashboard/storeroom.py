"""Operator view. Only the signed-in dashboard can reach the register in live mode."""
import csv
import io
from datetime import datetime, timezone
import streamlit as st


def location(row):
    return f"{row['room']} → Rack {row['rack']} → Shelf {row['shelf']} → Bin {row['bin']}"


def timestamp(row):
    return datetime.fromtimestamp(row["updated"], timezone.utc).strftime("%Y-%m-%d %H:%M UTC")


def status(row):
    if not row["verified"]:
        return "Needs ID or check"
    return "Available" if row["qty"] else "Empty"


def handover(rows):
    buf = io.StringIO()
    columns = ["id", "code", "description", "room", "rack", "shelf", "bin", "qty",
               "status", "operator", "last_update", "revision"]
    writer = csv.DictWriter(buf, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for row in rows:
        safe = {k: ("'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v)
                for k, v in row.items()}
        writer.writerow(dict(safe, status=status(row), last_update=timestamp(row)))
    return buf.getvalue().encode("utf-8-sig")


def prompt(api, code):
    if not code.strip() or len(code) > 64:
        return
    items = api("/storeroom", q=code, exact=True).get("items", [])
    if items:
        st.success("Checked stock in your storeroom. Check the bin before asking suppliers.")
        for r in items:
            st.text(f"{r['code']} × {r['qty']}   |   {location(r)}   |   {timestamp(r)}")
        st.caption("Use Storeroom to record an issue. Sending a supplier request remains optional.")
    else:
        st.caption("No checked local match recorded. An uncounted bin may still hold the part.")


def show(api):
    st.caption("Junction 2027 · PS 02 · S2")
    st.subheader("Rebuild the register, one bin at a time")
    st.write("Give each rack, shelf and bin a short label. Record what you see. Leave an unreadable "
             "code blank and describe the part so the next shift can identify it.")
    rows = api("/storeroom")["items"]
    a, b, c = st.columns(3)
    a.metric("Bins recorded", len({location(r) for r in rows}))
    b.metric("Need checking", sum(not r["verified"] for r in rows))
    c.metric("Checked units", sum(r["qty"] for r in rows if r["verified"]))
    if note := st.session_state.pop("store_note", ""):
        st.success(note)
    if rows:
        st.download_button("Download shift handover CSV", handover(rows), "SpareSetu_storeroom.csv", "text/csv")
    query = st.text_input("Find by part number, description, machine or bin", max_chars=160)
    matches = api("/storeroom", q=query)["items"] if query.strip() else rows
    if st.checkbox("Only records needing a check"):
        matches = [r for r in matches if not r["verified"]]
    if matches:
        st.dataframe([{"Marking": r["code"] or "Unidentified", "Description": r["description"],
                       "Location": location(r), "Count": r["qty"], "Status": status(r),
                       "Operator": r["operator"], "Updated": timestamp(r)}
                      for r in matches], hide_index=True)
    elif rows:
        st.info("No recorded match. Try another name or check an uncounted shelf.")
    else:
        st.info("The storeroom starts empty. Supplier listings never count as local stock.")
    ids = {r["id"]: r for r in matches}
    def name(k):
        if not k:
            return "Record a new find"
        r = ids[k]
        return (r["code"] or r["description"]) + " · " + location(r)
    chosen = st.selectbox("Record a find or choose an existing entry", [""] + list(ids), format_func=name)
    row = ids.get(chosen, {})
    revision = row.get("revision", 0)
    token = f"{chosen}-{revision}" if chosen else f"new-{len(rows)}"
    with st.form("count-" + token, clear_on_submit=False):
        st.write("**Update this lot**" if row else "**New bin entry**")
        col1, col2 = st.columns(2)
        marking = col1.text_input("Full part code if known", row.get("code", ""), max_chars=64,
                                  placeholder="6205-2RS", key="mark"+token)
        description = col2.text_input("Description or machine", row.get("description", ""), max_chars=160,
                                      placeholder="Black bearing near conveyor motor", key="desc"+token)
        place = {}
        for col, k in zip(st.columns(4), ("room", "rack", "shelf", "bin")):
            place[k] = col.text_input(k.title(), row.get(k, ""), max_chars=48 if k == "room" else 32, key=k+token)
        a, b = st.columns(2)
        qty = a.number_input("Physical count", 0, 999999, row.get("qty", 1), step=1, key="qty"+token)
        operator = b.text_input("Counted by", max_chars=60, key="counter"+token)
        checked = st.checkbox("I checked the complete marking, location and quantity in person.", key="check"+token)
        st.caption("Unchecked entries are clues only. Editing the location moves the whole lot. A zero count keeps the bin history.")
        if st.form_submit_button("Save count", type="primary"):
            result = api("/storeroom", dict(place, code=marking, description=description, qty=qty,
                         verified=checked, operator=operator, id=chosen, revision=revision))
            st.session_state.store_note = f"Saved at {location(result)}. {status(result)}."
            st.rerun()
    if row:
        if row["verified"] and row["qty"]:
            with st.form("issue-" + token):
                st.text(f"Take one {row['code']} from {location(row)}. Current count {row['qty']}.")
                who = st.text_input("Issued by", max_chars=60, key="issuer"+token)
                if st.form_submit_button("Issue one unit"):
                    changed = api("/storeroom", dict(action="issue", id=chosen, revision=revision, operator=who))
                    st.session_state.store_note = f"Issued one. {changed['qty']} left in this bin."
                    st.rerun()
        st.subheader("Change history")
        for r in api("/storeroom/" + chosen + "/history")["changes"]:
            st.text(f"{timestamp(r)} · {r['operator']} · {r['action']} · {r['code'] or r['description']} "
                    f"× {r['qty']} · {location(r)} · {status(r)}")
