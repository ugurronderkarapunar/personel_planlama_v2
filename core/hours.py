"""Saat hesabı. Bayram/arefe saatleri 72 saatlik normal kapasiteye SAYILMAZ, ayrı kalemdir.

Gün kuralları (vardiya çıkışı = vardiya yapılan günün ertesi günü):
  normal gün : çalıştı 6 saat | çıkış 0
  arefe      : çıkış 10 (6+4) | çıkış yoksa 0 | çalıştı 6 (normal kalem; kuralda belirtilmediği için varsayım)
  bayram     : çalıştı 14 (6+8) | çıkış 6
"""
from __future__ import annotations

from datetime import timedelta

from .constants import DAY_AREFE, DAY_BAYRAM
from .models import Context, Person
from .schedule import iter_days, month_bounds, worked_dates
from .settings import DEFAULT_RULES, Rules


def day_hours(day_type: str, worked: bool, exit_day: bool, rules: Rules = DEFAULT_RULES) -> tuple:
    """(normal_saat, bayram_arefe_saat) döndürür."""
    normal = holiday = 0
    if worked:
        if day_type == DAY_BAYRAM:
            holiday += rules.bayram_worked_hours
        else:
            normal += rules.shift_hours
    if exit_day:
        if day_type == DAY_AREFE:
            holiday += rules.arefe_exit_hours
        elif day_type == DAY_BAYRAM:
            holiday += rules.bayram_exit_hours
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
        n, h = day_hours(dtype, w, e, ctx.rules)
        shifts += w
        normal_total += n
        holiday_total += h
        if w or e or n or h:
            rows.append({"date": d, "day_type": dtype, "worked": w, "exit": e,
                         "normal": n, "holiday": h})
    return {"shift_count": shifts, "normal_hours": normal_total,
            "holiday_hours": holiday_total, "days": rows}
