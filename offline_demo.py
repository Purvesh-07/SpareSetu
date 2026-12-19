"""Walk the same workflow without a server, provider accounts or permanent database."""
import tempfile
from pathlib import Path
from app import config
from app.db.models import setup
from app.dispatch.broadcaster import create,respond
from app.kpi.metrics import snapshot
from app.sentinel.ingest import record

def run():
    with tempfile.TemporaryDirectory() as temp:
        config.DB=str(Path(temp)/"walkthrough.db")
        config.DEMO=True
        config.CHANNEL=config.MODE="demo"
        config.ORIGIN=(21.094,79.016)
        setup()
        create("engineer","6205 2rs","line down")
        job=snapshot()["jobs"][0]
        for d in job["dispatches"]:
            print(d["business"],d["item"],d["state"],d["km"],"km")
        first,second,third=job["dispatches"][:3]
        respond(first["id"],"no",first["business"])
        respond(second["id"],"yes",second["business"])
        try: respond(third["id"],"yes",third["business"])
        except ValueError as exc: print("Late response blocked:",exc)
        print("WINNER",snapshot()["jobs"][0]["match"]["name"])
        create("engineer","6204-2RS")
        alt=snapshot()["jobs"][0]["dispatches"][0]
        respond(alt["id"],"yes",alt["business"])
        print("Alternative awaiting review:",alt["item"])
        respond(alt["id"],"accept","engineer")
        print("METRICS",snapshot()["metrics"])
        for value in [0.1]*30+[0.6]*3: result=record("motor-01",value,3)
        print("Sensor replay created a practice request:",bool(result["rid"]))
        print("Done. Simulated data only. No messages sent.")

if __name__=="__main__": run()
