"""Kimin hangi gün vardiyada olduğunu hesaplar."""
from __future__ import annotations

from datetime import date, timedelta

from .constants import FIXED_LIKE
from .constants import STATUS_FIXED, STATUS_YARD_WATCH
from .models import Context, Person


def iter_days(start: date, end: date):
    d = start
    while d <= end:
        yield d
        d += timedelta(days=1)


def month_bounds(year: int, month: int) -> tuple:
    first = date(year, month, 1)
    nxt = date(year + (month == 12), month % 12 + 1, 1)
    return first, nxt - timedelta(days=1)


def week_bounds(d: date) -> tuple:
    monday = d - timedelta(days=d.weekday())
    return monday, monday + timedelta(days=6)


def is_on_leave(person_id: int, d: date, ctx: Context) -> bool:
    return any(l.person_id == person_id and l.start <= d <= l.end for l in ctx.leaves)


def fixed_shift_dates(person: Person, start: date, end: date, ctx: Context) -> set:
    """Düzenli vardiyalar: Sabit (vardiya günleri) ve Tersane Nöbet (nöbet günleri).

    İzinli günler hariçtir. Tersane 8-5 günleri gemi vardiyası değildir, dahil edilmez.
    """
    if person.status in FIXED_LIKE:
        weekdays = person.shift_days
    elif person.status == STATUS_YARD_WATCH:
        weekdays = person.yard_days
    else:
        return set()
    return {
        d for d in iter_days(start, end)
        if d.weekday() in weekdays and not is_on_leave(person.id, d, ctx)
    }


def worked_dates(person: Person, ctx: Context, start: date, end: date) -> set:
    """Gemi vardiyası yapılan günler = düzenli vardiyalar + önerilerle yapılan atamalar."""
    dates = fixed_shift_dates(person, start, end, ctx)
    dates |= {
        a.work_date for a in ctx.assignments
        if a.person_id == person.id and start <= a.work_date <= end
    }
    return dates


def weekly_shift_count(worked: set, d: date) -> int:
    monday, sunday = week_bounds(d)
    return sum(1 for w in worked if monday <= w <= sunday)
