from pathlib import Path
from secrets import token_urlsafe

target = Path(__file__).resolve().parents[1] / ".env"
with target.open("x", encoding="utf8") as file:
    for name in ("POSTGRES_PASSWORD", "DJANGO_SECRET_KEY"):
        file.write(f"{name}={token_urlsafe(48)}\n")
