"""Settings are read from the project root. Process variables take precedence."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
def load_env():
    source = ROOT / ".env"
    if source.is_file():
        for line in source.read_text(encoding="utf-8-sig").splitlines():
            if line.strip() and not line.lstrip().startswith("#") and "=" in line:
                k, value = line.split("=", 1)
                os.environ.setdefault(k.strip(), value.strip().strip('"').strip("'"))
load_env()
env = os.getenv
MODE = env("MODE", "demo").lower()
if MODE not in {"demo", "live"}:
    raise ValueError("MODE must be demo or live")
DEMO = MODE == "demo"
DB = env("DATABASE_URL") or str(ROOT / ("practice.sqlite3" if DEMO else "live.sqlite3"))
ADMIN = env("ADMIN_KEY", "")
DEVICE_KEY = env("DEVICE_KEY", "")
CHANNEL = "demo" if DEMO else env("CHANNEL", "telegram")
if not DEMO and CHANNEL not in {"telegram","whatsapp"}:
    raise ValueError("Use telegram or whatsapp")
API = env("API_URL", "http://127.0.0.1:8000").rstrip("/")
ORIGIN = (float(env("ORIGIN_LAT","21.094")), float(env("ORIGIN_LON","79.016")))
RADIUS = float(env("RADIUS_KM","25"))
if not 0 < RADIUS <= 500:
    raise ValueError("Configure a radius from 0 to 500 km, excluding zero")
def require_secrets():
    if len(ADMIN)<24 or ADMIN.startswith("CHANGE"):
        raise RuntimeError("Run python setup_local.py to create a private .env")
    if len(DEVICE_KEY)<24 or ADMIN==DEVICE_KEY or DEVICE_KEY.startswith("CHANGE"):
        raise RuntimeError("Provide a separate DEVICE_KEY with at least 24 characters")
