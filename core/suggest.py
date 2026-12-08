"""Öneri algoritması: uygun adayları puana göre sıralar, en fazla 4 aday döndürür."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from .constants import STATUS_RELIEF
from .models import Context
from .rules import Evaluation, evaluate, relation_strength, ship_evaluators


def oiler_score(oiler_id: int, ship_id: int, ctx: Context) -> Optional[float]:
    """Geminin çarkçı ve kaptanının verdiği puanların ortalaması.

    Yalnızca biri puan verdiyse o puan; hiç puan yoksa None (puansız).
    """
    ship = ctx.ships[ship_id]
    ids = {p.id for p in ship_evaluators(ship, ctx)}
    scores = [o.score for o in ctx.opinions
              if o.oiler_id == oiler_id and o.evaluator_id in ids and o.score is not None]
    return sum(scores) / len(scores) if scores else None


@dataclass
class Candidate:
    person_id: int
    name: str
    score: Optional[float]
    is_relief: bool
    relation: int
    warnings: list = field(default_factory=list)

    def explain(self) -> str:
        parts = [f"Puan {self.score:.1f}" if self.score is not None else "Puansız"]
        if self.is_relief:
            parts.append("izinci")
        parts.append({2: "bu gemide çalışmış", 1: "aynı makine tipinde çalışmış"}.get(self.relation, ""))
        return ", ".join(p for p in parts if p)


@dataclass
class SuggestionResult:
    candidates: list
    rejected: list  # elenenlerin Evaluation listesi (neden bilgisi için)

    @property
    def empty(self) -> bool:
        return not self.candidates


def sort_key(c: Candidate):
    """Puanlılar önce, puan büyükten küçüğe; eşitlikte izinci, sonra ilişki gücü, sonra ad."""
    return (c.score is None, -(c.score or 0), not c.is_relief, -c.relation, c.name)


def suggest(ship_id: int, d: date, ctx: Context, exclude_ids=(), limit: Optional[int] = None) -> SuggestionResult:
    limit = limit or ctx.rules.suggestion_limit
    ship = ctx.ships[ship_id]
    candidates, rejected = [], []
    for p in ctx.people.values():
        if p.id in exclude_ids:
            continue
        ev: Evaluation = evaluate(p, ship, d, ctx)
        if ev.eligible:
            candidates.append(Candidate(
                person_id=p.id, name=p.name, score=oiler_score(p.id, ship_id, ctx),
                is_relief=p.status == STATUS_RELIEF, relation=relation_strength(p, ship, ctx),
                warnings=ev.warnings))
        elif ev.reasons and ev.reasons[0].code not in ("ROL", "PASIF"):
            rejected.append(ev)
    candidates.sort(key=sort_key)
    return SuggestionResult(candidates=candidates[:limit], rejected=rejected)
