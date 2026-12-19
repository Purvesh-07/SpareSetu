"""Create private random settings, preserving any existing .env."""
from pathlib import Path
from secrets import token_urlsafe
import re

root = Path(__file__).resolve().parent
if __name__ == "__main__":
    template = (root/".env.example").read_text(encoding="utf-8")
    try:
        with (root/".env").open("x",encoding="utf-8") as f:
            f.write(re.sub(r"CHANGE_[A-Z]+", lambda _:token_urlsafe(32), template))
        print("Private .env created. Keep this file out of screenshots and source control.")
    except FileExistsError:
        print("Your existing .env was left unchanged.")
