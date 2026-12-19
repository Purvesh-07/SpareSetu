"""Send synthetic measurements to a running LOCAL practice API only."""
from app import config
import httpx

def replay():
    with httpx.Client(base_url="http://127.0.0.1:8000",timeout=10,trust_env=False) as client:
        if client.get("/health").json().get("mode")!="demo":
            raise SystemExit("Switch the local server to demo mode first.")
        for i,rms in enumerate([0.1]*30+[0.6]*3,1):
            response=client.post("/sentinel/features",headers={"X-Device-Key":config.DEVICE_KEY},
                json={"machine":"motor-01","rms":rms,"kurtosis":3})
            response.raise_for_status()
            if i>=30: print(i,response.json())
if __name__=="__main__": replay()
