"""Tüm tabloları JSON dosyasına yedekler. GitHub Actions (haftalık) veya elle çalıştırılır.

Kullanım:  SUPABASE_URL=... SUPABASE_KEY=... python scripts/backup.py
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from db.client import make_client  # noqa: E402
from db.repo import Repo  # noqa: E402


def build_backup(repo: Repo) -> dict:
    return repo.export_all()


def write_backup(data: dict, folder: Path) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"personel_planlama_{datetime.now():%Y%m%d_%H%M}.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    return path


def main() -> int:
    url, key = os.environ.get("SUPABASE_URL"), os.environ.get("SUPABASE_KEY")
    if not url or not key:
        print("SUPABASE_URL ve SUPABASE_KEY ortam değişkenleri gerekli.", file=sys.stderr)
        return 1
    repo = Repo(make_client(url, key), cache_ttl=0)
    data = build_backup(repo)
    path = write_backup(data, Path("backups"))
    print(f"Yedek yazıldı: {path}")
    for table, rows in data.items():
        print(f"  {table}: {len(rows)} kayıt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
