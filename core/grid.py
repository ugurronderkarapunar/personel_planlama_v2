"""Takvim ızgarası: her personelin her gündeki durumu (renkli tablo için)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from typing import Optional

from .constants import FIXED_LIKE
from .constants import STATUS_FIXED, STATUS_YARD_DAY, STATUS_YARD_WATCH
from .models import Context, Person
from .schedule import fixed_shift_dates, is_on_leave, worked_dates

# kod -> açıklama (gösterge için)
CODES = {
    "shift": "Sabit vardiya",
    "assigned": "Atanan vardiya",
    "watch": "Tersane nöbet",
    "yard": "Tersane 8-5",
    "leave": "İzinli",
    "exit": "Vardiya çıkışı",
    "off": "Haftalık izin",
    "rest": "Hafta izinli",
    "free": "Müsait",
}


@dataclass(frozen=True)
class Cell:
    code: str
    ship_id: Optional[int] = None


def person_cells(p: Person, days: list, ctx: Context) -> list:
    """days (ardışık günler) için hücre listesi döndürür."""
    first, last = days[0], days[-1]
    fixed = fixed_shift_dates(p, first - timedelta(days=1), last, ctx)
    assigned = {a.work_date: a.ship_id for a in ctx.assignments if a.person_id == p.id}
    worked = worked_dates(p, ctx, first - timedelta(days=1), last)
    cells = []
    for d in days:
        if is_on_leave(p.id, d, ctx):
            cells.append(Cell("leave"))
        elif d in assigned:
            cells.append(Cell("assigned", assigned[d]))
        elif d in fixed:
            cells.append(Cell("watch" if p.status == STATUS_YARD_WATCH else "shift",
                              p.yard_ship_id if p.status == STATUS_YARD_WATCH else p.ship_for_weekday(d.weekday())))
        elif p.status == STATUS_YARD_DAY and d.weekday() in p.yard_days:
            cells.append(Cell("yard"))
        elif (d - timedelta(days=1)) in worked:
            cells.append(Cell("exit"))
        elif p.weekly_off is not None and d.weekday() == p.weekly_off:
            cells.append(Cell("off"))
        elif p.status in FIXED_LIKE:
            cells.append(Cell("rest"))
        else:
            cells.append(Cell("free"))
    return cells
