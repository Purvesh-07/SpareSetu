import importlib.util
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app import config
from app.db.models import setup, tx
from app.registry.storeroom import record, listing, history


class StoreTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cfg = patch.multiple(config, DB=str(Path(tmp.name)/"shelf.sqlite3"), DEMO=True, MODE="demo",
                             CHANNEL="demo", ADMIN="a"*32, DEVICE_KEY="b"*32)
        cfg.start()
        self.addCleanup(cfg.stop)
        self.item = dict(room="Main", rack="A", shelf="2", bin="04", code="6205 2rs",
                         description="Conveyor motor 01", qty=1, verified=True, operator="Shift 1")
        setup()

    def test_ledger_starts_empty_and_survives_restart(self):
        with tx() as t:
            count = t.one("SELECT COUNT(*) AS n FROM stock_items")["n"]
        self.assertGreater(count, 0)
        self.assertEqual(listing(), [])
        first = record(self.item)
        setup()
        self.assertEqual(listing("6205-2RS", True), [first])
        with tx() as t:
            self.assertEqual(t.one("SELECT COUNT(*) AS n FROM stock_items")["n"], count)
            self.assertEqual(t.one("SELECT COUNT(*) AS n FROM requests")["n"], 0)

    def test_unidentified_find_and_verification(self):
        unknown = record(dict(self.item, code="", verified=False))
        self.assertEqual(listing("motor 01"), [unknown])
        self.assertEqual(listing("6205-2RS", True), [])
        marked = record(dict(unknown, code="6205-2RS"))
        self.assertEqual(listing("6205-2RS", True), [])
        checked = record(dict(marked, verified=True, operator="Shift 2"))
        self.assertEqual(listing("62052rs", True), [checked])
        self.assertEqual(listing("6205-ZZ", True), [])
        self.assertEqual(len(history(checked["id"])), 3)

    def test_move_zero_and_uncatalogued(self):
        row = record(dict(self.item, code="LINE-99/X"))
        moved = record(dict(row, rack="Y", bin="07"))
        self.assertEqual(listing("LINE-99/X", True), [moved])
        self.assertEqual(history(row["id"])[0]["action"], "move")
        self.assertEqual(history(row["id"])[1]["bin"], "04")
        record(dict(moved, qty=0))
        self.assertFalse(listing("LINE-99/X", True))

    def test_concurrent_issue(self):
        r = record(self.item)
        def issue(i):
            try:
                return record(dict(action="issue", id=r["id"], operator=str(i), revision=1))["qty"]
            except ValueError:
                return "blocked"
        with ThreadPoolExecutor(2) as pool:
            self.assertCountEqual(pool.map(issue, (1,2)), [0, "blocked"])
        self.assertEqual(listing()[0]["qty"], 0)
        self.assertEqual(history(r["id"])[0]["action"], "issue")
        with self.assertRaises(ValueError):
            record(dict(listing()[0], action="issue"))

    def test_validate_and_conflicts(self):
        for edit in (dict(qty=True), dict(qty=-1), dict(qty=0.2), dict(code=""), dict(rack=" "),
                     dict(verified="false"), dict(operator=""), dict(code="", verified=False, description="")):
            with self.assertRaises(ValueError):
                record(dict(self.item, **edit))
        r = record(self.item)
        with self.assertRaises(ValueError):
            record(dict(self.item, code="6205-2RS", rack="a"))
        r2 = record(dict(self.item, bin="05", verified=False))
        with self.assertRaises(ValueError):
            record(dict(r2, action="issue"))
        with self.assertRaises(ValueError):
            record(dict(r2, bin="04"))
        self.assertEqual(len(listing()), 2)
        self.assertEqual(listing("6205-2RS", True), [r])

    @unittest.skipUnless(all(importlib.util.find_spec(m) for m in ("fastapi", "httpx")), "Install web stack")
    def test_admin_only_and_history(self):
        from fastapi.testclient import TestClient
        from app import main
        with patch.object(main, "polling", False), TestClient(main.app) as c:
            self.assertEqual(c.get("/storeroom").status_code, 403)
            self.assertEqual(c.post("/storeroom",json=self.item).status_code, 403)
            self.assertEqual(c.get("/storeroom/test/history").status_code, 403)
            c.headers.update({"X-Admin-Key":config.ADMIN})
            r = c.post("/storeroom",json=self.item).json()
            self.assertEqual(c.get("/storeroom",params={"q":"6205-2RS","exact":True}).json()["items"],[r])
            self.assertEqual(c.post("/storeroom",json=self.item).status_code,400)
            self.assertEqual(c.get("/storeroom/"+r["id"]+"/history").json()["changes"][0]["operator"],"Shift 1")

    @unittest.skipUnless(all(importlib.util.find_spec(m) for m in ("streamlit","httpx","fastapi")), "Install web stack")
    def test_dashboard_capture_and_lookup(self):
        import httpx
        from fastapi.testclient import TestClient
        from streamlit.testing.v1 import AppTest
        from app import main
        with patch.object(main, "polling", False), TestClient(main.app) as client:
            def local(method,url,**kwargs):
                return client.request(method,url.removeprefix(config.API),headers=kwargs["headers"],
                                      params=kwargs["params"],json=kwargs["json"])
            with patch.object(httpx,"request",side_effect=local):
                ui = AppTest.from_file(str(config.ROOT/"dashboard/app.py")).run(timeout=30)
                ui.sidebar.radio[0].set_value("Storeroom").run(timeout=20)
                self.assertFalse(ui.exception)
                for widget in ui.text_input:
                    if widget.label in ("Room","Rack","Shelf","Bin"):
                        widget.set_value(self.item[widget.label.lower()])
                    if widget.label == "Full part code if known":
                        widget.set_value("6205-2RS")
                    if widget.label == "Counted by":
                        widget.set_value("Test")
                ui.checkbox[-1].check()
                next(b for b in ui.button if b.label=="Save count").click().run(timeout=20)
                self.assertFalse(ui.exception)
                self.assertTrue(listing("6205-2RS",True))
                ui.sidebar.radio[0].set_value("Live requests").run(timeout=20)
                self.assertFalse(ui.exception)
                self.assertTrue(any("Bin 04" in e.value for e in ui.text))
