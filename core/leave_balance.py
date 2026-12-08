"""Yıllık izin bakiyesi."""
from __future__ import annotations

from datetime import date

from .schedule import iter_days

ANNUAL = "Yıllık"


def annual_days_used(leaves, person_id: int, year: int) -> int:
    """Verilen yıl içine düşen yıllık izin günleri (yıl sınırını aşan izinler bölünür)."""
    start_y, end_y = date(year, 1, 1), date(year, 12, 31)
    total = 0
    for l in leaves:
        if l.person_id != person_id or l.leave_type != ANNUAL:
            continue
        s, e = max(l.start, start_y), min(l.end, end_y)
        if s <= e:
            total += (e - s).days + 1
    return total


def remaining(entitlement: int, used: int) -> int:
    return entitlement - used
