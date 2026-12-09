"""Günlük vardiya özetini Telegram'a gönderir (GitHub Actions ile her sabah).

Gerekli ortam değişkenleri: SUPABASE_URL, SUPABASE_KEY, TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID
Kullanım:  python scripts/daily_report.py            (gönderir)
           python scripts/daily_report.py --dry-run  (göndermez, yalnızca uzunluğu yazar)
Not: Mesaj metni log'a YAZILMAZ (personel adları içerir); yalnızca karakter sayısı yazılır.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.digest import daily_digest  # noqa: E402
from db.client import make_client  # noqa: E402
from db.repo import Repo  # noqa: E402
from services.context_builder import build_context, load_calendar  # noqa: E402

TELEGRAM_LIMIT = 4000  # Telegram mesaj sınırı 4096


def chunks(text: str, limit: int = TELEGRAM_LIMIT) -> list:
    """Uzun mesajı satır sınırlarından bölerek parçalar."""
    parts, cur = [], ""
    for line in text.splitlines():
        if len(cur) + len(line) + 1 > limit and cur:
            parts.append(cur)
            cur = ""
        cur += line + "\n"
    if cur.strip():
        parts.append(cur)
    return parts


def send_telegram(token: str, chat_id: str, text: str) -> None:
    for part in chunks(text):
        body = json.dumps({"chat_id": chat_id, "text": part}).encode("utf-8")
        req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage", data=body,
                                     headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            if resp.status != 200:
                raise RuntimeError(f"Telegram yanıtı: {resp.status}")


def main(argv=None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    env = os.environ
    need = ["SUPABASE_URL", "SUPABASE_KEY"] + ([] if "--dry-run" in argv else ["TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"])
    missing = [k for k in need if not env.get(k)]
    if missing:
        print("Eksik ortam değişkenleri: " + ", ".join(missing), file=sys.stderr)
        return 1
    repo = Repo(make_client(env["SUPABASE_URL"], env["SUPABASE_KEY"]), cache_ttl=0)
    today = datetime.now(ZoneInfo("Europe/Istanbul")).date()
    ctx = build_context(repo, load_calendar(repo))
    text = daily_digest(ctx, today)
    if "--dry-run" in argv:
        print(f"Dry-run: {len(text)} karakterlik mesaj hazırlandı.")
        return 0
    send_telegram(env["TELEGRAM_BOT_TOKEN"], env["TELEGRAM_CHAT_ID"], text)
    print(f"Telegram'a gönderildi ({len(text)} karakter).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
