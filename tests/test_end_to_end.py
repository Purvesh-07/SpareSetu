import json, tempfile, unittest, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch
from app import config
from app.db.models import setup,tx
from app.dispatch.broadcaster import create,respond,cancel_in
from app.dispatch.timers import tick
from app.kpi.metrics import snapshot
from app.registry.importer import parse_file,save
from app.sentinel.ingest import record

class Workflow(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cfg=patch.multiple(config,DB=str(Path(tmp.name)/"demo.db"),DEMO=True,MODE="demo",CHANNEL="demo",ORIGIN=(21.094,79.016))
        cfg.start()
        self.addCleanup(cfg.stop)
        setup()

    def job(self):
        return snapshot()["jobs"][0]

    def test_first_wins(self):
        create("E","6205 2RS","line down")
        ds=self.job()["dispatches"]
        def yes(d):
            try: return respond(d["id"],"yes",d["business"])
            except ValueError: return "blocked"
        with ThreadPoolExecutor(max_workers=3) as pool:
            results=list(pool.map(yes,ds[:3]))
        self.assertEqual(results.count("confirmed"),1)
        self.assertEqual(sum(d["state"]=="won" for d in self.job()["dispatches"]),1)
        self.assertEqual(snapshot()["metrics"]["hit_rate_pct"],100)

    def test_conditional(self):
        create("E","6204-2RS")
        d=self.job()["dispatches"][0]
        self.assertEqual(d["relation"],"conditional")
        self.assertEqual(respond(d["id"],"yes",d["business"]),"pending")
        self.assertIsNone(self.job()["winner"])
        with self.assertRaises(ValueError): respond(d["id"],"accept","stranger")
        self.assertEqual(respond(d["id"],"accept","E"),"confirmed")
        self.assertEqual(self.job()["offered"],"6204-ZZ")

    def test_reject(self):
        create("E","6204-2RS")
        d=self.job()["dispatches"][0]
        respond(d["id"],"yes",d["business"])
        respond(d["id"],"reject","E")
        self.assertIsNone(self.job()["locked"])

    def test_no_and_widen(self):
        create("E","6205-2RS","normal")
        self.assertEqual(sum(d["state"]=="waiting" for d in self.job()["dispatches"]),2)
        tick(time.time()+61)
        self.assertTrue(all(d["state"]=="waiting" for d in self.job()["dispatches"]))
        for d in self.job()["dispatches"]: respond(d["id"],"no",d["business"])
        self.assertEqual(self.job()["status"],"declined")

    def test_unauthorized_and_cancel(self):
        rid=create("E","A-42")
        d=self.job()["dispatches"][0]
        with self.assertRaises(ValueError): respond(d["id"],"yes","stranger")
        with tx(True) as t: cancel_in(t,rid,"E")
        with self.assertRaises(ValueError): respond(d["id"],"yes",d["business"])

    def test_expiry(self):
        create("E","A-42","line down")
        tick(time.time()+301)
        self.assertEqual(self.job()["status"],"expired")

    def test_unknown_and_radius(self):
        with self.assertRaises(ValueError): create("E","BAD")
        create("E","6205-2RS",origin=[0,0])
        self.assertEqual(self.job()["status"],"no_match")

    def test_stock_change(self):
        create("E","A-42")
        d=self.job()["dispatches"][0]
        with tx(True) as t: t.run("UPDATE stock_items SET qty=0")
        with self.assertRaises(ValueError): respond(d["id"],"yes",d["business"])

    def test_import(self):
        raw=(config.ROOT/"data/demo_stock/additional.csv").read_bytes()
        rows=parse_file("x.csv",raw)
        with tx(True) as t: save(t,rows,"file")
        create("E","6205-2RS")
        self.assertEqual(self.job()["dispatches"][0]["business"],"H9")
        with self.assertRaises(ValueError): parse_file("x.csv",raw+b"bad,data\n")

    def test_sensor_replay(self):
        for v in [0.1]*30+[0.5]*3: result=record("motor-01",v,3)
        self.assertTrue(result["alert"])
        self.assertEqual(result["rid"],self.job()["id"])
        self.assertIsNone(record("motor-01",0.6,3)["rid"])
        self.assertEqual(snapshot()["metrics"]["requests"],1)

    def test_demo_no_delivery(self):
        create("E","A42")
        with tx() as t: self.assertFalse(t.all("SELECT * FROM outbox"))
