"""Uyarılar: aylık saat kapasitesine yaklaşan veya haftalık sınırı dolan personel."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from .constants import ROLE_OILER, STATUS_RELIEF, STATUS_YARD_DAY
from .hours import month_summary
from .models import Context
from .schedule import week_bounds, weekly_shift_count, worked_dates

# Sabit ve nöbetçilerin düzenli vardiyası zaten haftada 3 / ayda 72 saati doldurabildiği için
# uyarı yalnızca atama havuzundaki personel için üretilir.
ALERT_STATUSES = (STATUS_RELIEF, STATUS_YARD_DAY)


@dataclass(frozen=True)
class Alert:
    person_id: int
    name: str
    level: str   # "kritik" | "uyarı"
    text: str


def build_alerts(ctx: Context, d: date) -> list:
    r = ctx.rules
    out = []
    monday, sunday = week_bounds(d)
    for p in ctx.people.values():
        if not p.active or p.role != ROLE_OILER or p.status not in ALERT_STATUSES:
            continue
        normal = month_summary(p, d.year, d.month, ctx)["normal_hours"]
        if normal >= r.monthly_capacity:
            out.append(Alert(p.id, p.name, "kritik", f"Aylık kapasite doldu ({normal}/{r.monthly_capacity} saat)"))
        elif normal >= r.warn_hours:
            out.append(Alert(p.id, p.name, "uyarı", f"Aylık kapasiteye yaklaşıyor ({normal}/{r.monthly_capacity} saat)"))
        count = weekly_shift_count(worked_dates(p, ctx, monday - timedelta(days=1), sunday), d)
        if count >= r.max_weekly_shifts:
            out.append(Alert(p.id, p.name, "uyarı", f"Haftalık sınıra ulaştı ({count}/{r.max_weekly_shifts} vardiya)"))
    out.sort(key=lambda a: (a.level != "kritik", a.name))
    return out
