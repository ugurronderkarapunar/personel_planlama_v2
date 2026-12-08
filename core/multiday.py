"""Çok günlü planlama: bir gemi için birkaç günü sırayla, kurallara uyarak planlar."""
from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date

from .models import Assignment, Context
from .suggest import Candidate, suggest


@dataclass
class DayPlan:
    day: date
    need: int
    picks: list = field(default_factory=list)   # [Candidate]

    @property
    def shortfall(self) -> int:
        return self.need - len(self.picks)


def plan_days(ship_id: int, days: list, ctx: Context, need=1, exclude_ids=()) -> list:
    """Her gün için en uygun adayları seçer.

    Seçilen kişiler sonraki günlerin hesabına katılır; böylece vardiya çıkışı, haftalık sınır
    ve aylık kapasite kuralları günler arasında da korunur. Gerçek veri DEĞİŞMEZ.
    """
    work = replace(ctx, assignments=list(ctx.assignments))
    plans = []
    for d in sorted(days):
        n = need.get(d, 1) if isinstance(need, dict) else need
        plan = DayPlan(day=d, need=n)
        for _ in range(n):
            res = suggest(ship_id, d, work, exclude_ids=exclude_ids, limit=1)
            if res.empty:
                break
            pick: Candidate = res.candidates[0]
            plan.picks.append(pick)
            work.assignments.append(Assignment(pick.person_id, ship_id, d))
        plans.append(plan)
    return plans
