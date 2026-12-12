"""Haftalık plan taslağı: eksik gün-gemi boşluklarını sırayla, kurallara uyarak önerir.

Taslak yalnızca ÖNERİDİR; veritabanına yazmaz. Her seçim çalışma kopyasına eklenir, böylece
aynı kişi aynı gün iki gemiye, ya da kurallara aykırı biçimde iki güne bölünmez.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

from .models import Assignment, Context
from .overview import day_overview
from .schedule import iter_days
from .suggest import suggest


@dataclass
class DraftItem:
    day: object
    ship_id: int
    ship_name: str
    person_id: int
    person_name: str
    is_relief: bool


@dataclass
class DraftResult:
    items: list = field(default_factory=list)      # [DraftItem]
    unfilled: list = field(default_factory=list)   # [(gün, gemi adı)]: aday bulunamadı


def draft_period(ctx: Context, start, end) -> DraftResult:
    """start..end aralığındaki boşlukları doldurur. ctx ve gerçek atamalar DEĞİŞMEZ."""
    work = replace(ctx, assignments=list(ctx.assignments))
    res = DraftResult()
    for d in iter_days(start, end):
        # Bir gemideki seçim yalnızca o geminin eksiğini değiştirir; bu yüzden gün özeti gün başına bir kez
        # hesaplanır (gemi başına yeniden hesaplamak aynı sonucu verir ama çok daha yavaştır).
        overview = {s.ship.id: s.missing for s in day_overview(d, work).ships}
        for ship in sorted(ctx.ships.values(), key=lambda s: s.name):
            for _ in range(overview.get(ship.id, 0)):
                r = suggest(ship.id, d, work, limit=1)
                if r.empty:
                    res.unfilled.append((d, ship.name))
                    break
                c = r.candidates[0]
                res.items.append(DraftItem(d, ship.id, ship.name, c.person_id, c.name, c.is_relief))
                work.assignments.append(Assignment(c.person_id, ship.id, d))
    return res
