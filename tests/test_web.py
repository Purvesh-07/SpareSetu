"""Installed-stack checks. Use an isolated file even if the user has live credentials."""
import unittest, tempfile, importlib.util
from unittest.mock import patch
from pathlib import Path
from app import config

class InstalledStack(unittest.TestCase):
    @unittest.skipUnless(all(importlib.util.find_spec(m) for m in ("fastapi","httpx")),"Install requirements.txt to test FastAPI")
    def test_api(self):
        from fastapi.testclient import TestClient
        from app import main
        with tempfile.TemporaryDirectory() as d, patch.multiple(config,DB=str(Path(d)/"demo.sqlite3"),
                ADMIN="x"*36,DEVICE_KEY="y"*36,MODE="demo",DEMO=True,CHANNEL="demo",ORIGIN=(21.094,79.016)),patch.object(main,"polling",False):
            with TestClient(main.app) as c:
                self.assertEqual(c.get("/health").json()["mode"],"demo")
                self.assertEqual(c.get("/board").status_code,403)
                c.headers.update({"X-Admin-Key":config.ADMIN})
                r=c.post("/requests",json={"code":"6205-2RS"}).json()["id"]
                did=c.get("/requests/"+r).json()["dispatches"][0]["id"]
                self.assertEqual(c.post("/dispatches/"+did+"/reply",json={"action":"yes"}).json()["status"],"confirmed")
                self.assertEqual(c.get("/kpi").json()["confirmed"],1)
                self.assertEqual(c.post("/sentinel/features",json={}).status_code,403)

    @unittest.skipUnless(importlib.util.find_spec("openpyxl"),"Install requirements.txt to test XLSX")
    def test_xlsx(self):
        import io,openpyxl
        from app.registry.importer import COLUMNS,parse_file
        w=openpyxl.Workbook()
        w.active.append(COLUMNS)
        w.active.append(["H9","Test","Hingna",21,79,"Demo","A42",2])
        buffer=io.BytesIO()
        w.save(buffer)
        self.assertEqual(parse_file("demo.xlsx",buffer.getvalue())[0]["code"],"A-42")

    @unittest.skipUnless(importlib.util.find_spec("streamlit"),"Install requirements.txt to test Streamlit")
    def test_streamlit(self):
        from streamlit.testing.v1 import AppTest
        from unittest.mock import Mock
        import httpx
        def fake(method,url,**kwargs):
            r=Mock(status_code=200)
            r.json.return_value={"mode":"demo"} if url.endswith("/health") else {
                "metrics":{"requests":0,"confirmed":0,"median_minutes":None,"hit_rate_pct":None,"pending":0},
                "failed":0,"jobs":[],"stock":[],"events":[]}
            return r
        with patch.object(httpx,"request",side_effect=fake):
            page=AppTest.from_file(str(config.ROOT/"dashboard/app.py")).run(timeout=20)
            self.assertFalse(page.exception)
            for name in ("Map","Stock registry","Performance"):
                page.sidebar.radio[0].set_value(name).run(timeout=20)
                self.assertFalse(page.exception)
