"""Saat hesabı. Bayram/arefe saatleri 72 saatlik normal kapasiteye SAYILMAZ, ayrı kalemdir.

Gün kuralları (vardiya çıkışı = vardiya yapılan günün ertesi günü):
  normal gün : çalıştı 6 saat | çıkış 0
  arefe      : çıkış 10 (6+4) | çıkış yoksa 0 | çalıştı 6 (normal kalem; kuralda belirtilmediği için varsayım)
  bayram     : çalıştı 14 (6+8) | çıkış 6
"""
from __future__ import annotations

from datetime import timedelta

from .constants import (
    AREFE_EXIT_HOURS, BAYRAM_EXIT_HOURS, BAYRAM_WORKED_HOURS, DAY_AREFE,
    DAY_BAYRAM, SHIFT_HOURS,
)
from .models import Context, Person
from .schedule import iter_days, month_bounds, worked_dates


def day_hours(day_type: str, worked: bool, exit_day: bool) -> tuple:
    """(normal_saat, bayram_arefe_saat) döndürür."""
    normal = holiday = 0
    if worked:
        if day_type == DAY_BAYRAM:
            holiday += BAYRAM_WORKED_HOURS
        else:
            normal += SHIFT_HOURS
    if exit_day:
        if day_type == DAY_AREFE:
            holiday += AREFE_EXIT_HOURS
        elif day_type == DAY_BAYRAM:
            holiday += BAYRAM_EXIT_HOURS
    return normal, holiday


def month_summary(person: Person, year: int, month: int, ctx: Context) -> dict:
    """Bir personelin aylık vardiya sayısı ve saatleri."""
    first, last = month_bounds(year, month)
    worked = worked_dates(person, ctx, first - timedelta(days=1), last)
    rows, shifts, normal_total, holiday_total = [], 0, 0, 0
    for d in iter_days(first, last):
        w = d in worked
        e = (d - timedelta(days=1)) in worked
        dtype = ctx.calendar.day_type(d)
        n, h = day_hours(dtype, w, e)
        shifts += w
        normal_total += n
        holiday_total += h
        if w or e or n or h:
            rows.append({"date": d, "day_type": dtype, "worked": w, "exit": e,
                         "normal": n, "holiday": h})
    return {"shift_count": shifts, "normal_hours": normal_total,
            "holiday_hours": holiday_total, "days": rows}
