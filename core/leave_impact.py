"""İzin etki analizi: bir izin girilirse hangi günlerde eksik oluşur, yerine aday bulunur mu?"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date

from .constants import STATUS_FIXED, STATUS_YARD_WATCH
from .models import Context, Leave
from .multiday import plan_days
from .overview import day_overview
from .schedule import iter_days


@dataclass
class DayImpact:
    day: date
    ship_name: str
    need: int      # bu izin yüzünden yeni oluşan eksik kişi sayısı
    covered: int   # yerine aday bulunan kişi sayısı

    @property
    def shortfall(self) -> int:
        return self.need - self.covered


def leave_impact(person_id: int, start: date, end: date, ctx: Context) -> list:
    """Gerçek veriyi DEĞİŞTİRMEDEN, izin girilirse oluşacak eksikleri ve karşılanabilirliği hesaplar."""
    p = ctx.people.get(person_id)
    if p is None:
        return []
    ship_id = p.ship_id if p.status == STATUS_FIXED else (p.yard_ship_id if p.status == STATUS_YARD_WATCH else None)
    if ship_id is None or ship_id not in ctx.ships:
        return []
    ctx2 = replace(ctx, leaves=list(ctx.leaves) + [Leave(person_id, start, end, "Yıllık")])
    need = {}
    for d in iter_days(start, end):
        before = next(s for s in day_overview(d, ctx).ships if s.ship.id == ship_id).missing
        after = next(s for s in day_overview(d, ctx2).ships if s.ship.id == ship_id).missing
        if after > before:
            need[d] = after - before
    if not need:
        return []
    plans = plan_days(ship_id, list(need), ctx2, need=need, exclude_ids={person_id})
    name = ctx.ships[ship_id].name
    return [DayImpact(pl.day, name, pl.need, len(pl.picks)) for pl in plans]
