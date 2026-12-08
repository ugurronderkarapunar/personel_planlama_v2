"""Bayram ve arefe takvimi (config/holidays.json)."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from .constants import DAY_AREFE, DAY_BAYRAM, DAY_NORMAL
from .errors import AppError

DEFAULT_PATH = Path(__file__).resolve().parent.parent / "config" / "holidays.json"


class HolidayCalendar:
    """Günün tipini verir: 'arefe', 'bayram' veya 'normal'.

    - Kayıt tipleri: arefe, bayram, resmi_tatil.
    - resmi_tatil saat hesabında bayram gibi işlenir.
    - Aynı gün hem arefe hem bayram işaretliyse ARAFE önceliklidir.
    """

    def __init__(self, entries: dict | None = None):
        # date -> set of ham tipler
        self._entries: dict = {}
        for d, kind in (entries or {}).items():
            self._entries.setdefault(d, set()).add(kind)

    @classmethod
    def from_file(cls, path: Path = DEFAULT_PATH) -> "HolidayCalendar":
        try:
            data = json.loads(Path(path).read_text(encoding="utf-8"))
            cal = cls()
            for item in data["holidays"]:
                d = date.fromisoformat(item["date"])
                cal._entries.setdefault(d, set()).add(item["type"])
            return cal
        except (OSError, ValueError, KeyError) as exc:
            raise AppError("ERR-PLN-005", str(exc)) from exc

    @classmethod
    def from_rows(cls, rows) -> "HolidayCalendar":
        """Veritabanı satırlarından ({'date','type'}) takvim kurar."""
        cal = cls()
        for r in rows:
            raw = r.get("holiday_date") or r.get("date")
            d = raw if isinstance(raw, date) else date.fromisoformat(str(raw)[:10])
            cal._entries.setdefault(d, set()).add(r["type"])
        return cal

    def day_type(self, d: date) -> str:
        kinds = self._entries.get(d)
        if not kinds:
            return DAY_NORMAL
        if "arefe" in kinds:
            return DAY_AREFE
        return DAY_BAYRAM  # bayram veya resmi_tatil

    def name_of(self, d: date) -> str:
        return ", ".join(sorted(self._entries.get(d, ())))

    def covers_year(self, year: int) -> bool:
        return any(d.year == year for d in self._entries)
