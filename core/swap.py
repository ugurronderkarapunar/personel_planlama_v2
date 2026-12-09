"""Vardiya takası: iki atamayı (kişi, gemi, gün) kurallara uyarak değiştirir."""
from __future__ import annotations

from dataclasses import dataclass, field, replace

from .models import Assignment, Context
from .rules import evaluate


@dataclass
class SwapCheck:
    problems: list = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def check_swap(a1: Assignment, a2: Assignment, ctx: Context) -> SwapCheck:
    """A (a1) ile B (a2) takas edilince: B, a1'in gemi ve gününe; A, a2'nin gemi ve gününe geçer.

    İki taraf da o gemi/gün için tüm öneri kurallarını (izin, vardiya çıkışı, haftalık sınır,
    aylık kapasite, veto, geçmiş) yeniden sağlamalıdır.
    """
    chk = SwapCheck()
    if a1.person_id == a2.person_id:
        chk.problems.append("Aynı kişinin iki vardiyası takas edilemez.")
        return chk
    if a1.ship_id == a2.ship_id and a1.work_date == a2.work_date:
        chk.problems.append("İki vardiya aynı gemi ve günde; takas bir şey değiştirmez.")
        return chk
    a, b = ctx.people[a1.person_id], ctx.people[a2.person_id]
    base = replace(ctx, assignments=[x for x in ctx.assignments if x not in (a1, a2)])
    for ev, ship_id, d in (
        (evaluate(b, ctx.ships[a1.ship_id], a1.work_date, base), a1.ship_id, a1.work_date),
        (None, a2.ship_id, a2.work_date),
    ):
        if ev is None:
            moved = replace(base, assignments=base.assignments + [Assignment(b.id, a1.ship_id, a1.work_date)])
            ev = evaluate(a, ctx.ships[a2.ship_id], a2.work_date, moved)
            who = a
        else:
            who = b
        for r in ev.reasons:
            chk.problems.append(f"{who.name} → {ctx.ships[ship_id].name} {d:%d.%m.%Y}: {r.text}")
    return chk
