import hashlib,hmac,importlib.util,json,os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch,Mock
from app import config
from app.channels import base
from app.db.models import setup,tx
from app.registry.importer import save,parse_file,link
from app.kpi.metrics import snapshot

class Chat(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        cfg=patch.multiple(config,DB=str(Path(tmp.name)/"fake.db"),MODE="live",DEMO=False,CHANNEL="telegram",ORIGIN=(21.094,79.016))
        cfg.start()
        self.addCleanup(cfg.stop)
        setup()
        with tx(True) as t: save(t,parse_file("s.csv",(config.ROOT/"data/demo_stock/stock.csv").read_bytes()),"test")
        link("H1","12345")

    def test_duplicate_and_confirmation(self):
        event=dict(id="1",owner="99999",text="LINE DOWN 6205-2RS")
        base.receive(event)
        base.receive(event)
        with tx() as t:
            rows=t.all("SELECT * FROM outbox")
            self.assertEqual(len(rows),1)
            self.assertFalse(t.all("SELECT * FROM requests"))
        action=json.loads(rows[0]["buttons"])[0][1]
        base.receive(dict(id="2",owner="99999",action=action))
        base.receive(dict(id="3",owner="99999",action=action))
        self.assertEqual(snapshot()["metrics"]["requests"],1)
        d=snapshot()["jobs"][0]["dispatches"][0]
        base.receive(dict(id="4",owner="12345",action="yes:"+d["id"]))
        self.assertEqual(snapshot()["metrics"]["confirmed"],1)
        fake=Mock()
        with patch.object(base,"adapter",return_value=fake): base.drain()
        self.assertTrue(any("Demo desk 1" in x.args[1] for x in fake.send.call_args_list))

    def test_no_cloud_without_consent(self):
        with patch.dict(os.environ,{"GEMINI_API_KEY":"stub"}),patch.object(base,"media_read",return_value=None) as read:
            base.receive(dict(id="photo",owner="99999",media="demo",voice=False))
            read.assert_called_once_with("demo",False,False)
            with tx() as t:
                row=t.one("SELECT * FROM outbox")
                cancel=json.loads(row["buttons"])[1][1]
            base.receive(dict(id="cancel",owner="99999",action=cancel))
            self.assertEqual(read.call_count,1)
            self.assertEqual(snapshot()["metrics"]["requests"],0)

    @unittest.skipUnless(importlib.util.find_spec("httpx"),"Requires httpx")
    def test_webhook_parsers(self):
        from app.channels import telegram,whatsapp
        fake={"update_id":1,"message":{"from":{"id":7},"chat":{"type":"private","id":7},"text":"A42"}}
        self.assertEqual(telegram.parse(fake)[0]["owner"],"7")
        fake["message"]["chat"]["type"]="group"
        self.assertFalse(telegram.parse(fake))
        with patch.dict(os.environ,{"WA_APP_SECRET":"test","WA_PHONE_ID":"42"}):
            raw=b"test"
            sig="sha256="+hmac.new(b"test",raw,hashlib.sha256).hexdigest()
            self.assertTrue(whatsapp.authorized(raw,sig))
            self.assertFalse(whatsapp.authorized(b"changed",sig))
            val={"metadata":{"phone_number_id":"42"},"messages":[{"type":"text","id":"W","from":"8","text":{"body":"A42"}}]}
            self.assertEqual(whatsapp.parse({"entry":[{"changes":[{"value":val}]}]})[0]["text"],"A42")
