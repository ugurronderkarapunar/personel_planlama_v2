"""Öneri algoritması: uygun adayları puana göre sıralar, en iyi `limit` adayı döndürür.

Her uygun olmayan ya da listelenmeyen kişi için neden `notes` içinde yazılır.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from .constants import STATUS_RELIEF
from .hours import month_summary
from .models import Context
from .rules import Evaluation, evaluate, relation_strength
from .scoring import decide, overall_score


def score_for(p, ctx: Context) -> Optional[float]:
    """Kişinin pörtföy sahibinin girdiği kriterlerden ortalama puanı (puansızsa None)."""
    return overall_score(p.role, ctx.person_scores.get(p.id, {}))


def flag_warnings(person_id: int, ctx: Context) -> list:
    """Kişinin aktif sorun uyarılarının metinleri (bilgi amaçlı; adayı elemez)."""
    out = []
    for f in ctx.person_flags:
        if f.person_id != person_id or not f.active:
            continue
        against = ctx.people.get(f.against_person_id) if f.against_person_id is not None else None
        target = f" ({against.name})" if against else ""
        note = f" — {f.note}" if f.note else ""
        out.append(f"Sorun uyarısı{target}: {f.flagger_user} tarafından bildirildi{note}")
    return out


@dataclass
class Candidate:
    person_id: int
    name: str
    score: Optional[float]
    is_relief: bool
    relation: int
    warnings: list = field(default_factory=list)
    month_hours: int = 0   # bu ayki normal saat (adil dağılım için)

    def explain(self) -> str:
        parts = [f"Puan {self.score:.1f}" if self.score is not None else "Puansız"]
        if self.is_relief:
            parts.append("izinci")
        parts.append({2: "bu gemide çalışmış", 1: "aynı makine tipinde çalışmış"}.get(self.relation, ""))
        parts.append(f"bu ay {self.month_hours} saat")
        return ", ".join(p for p in parts if p)


@dataclass
class SuggestionResult:
    candidates: list                                   # en iyi `limit` aday
    rejected: list = field(default_factory=list)       # kurallarca elenenlerin Evaluation listesi
    notes: list = field(default_factory=list)          # [(ad, neden)] önerilmeyenler ve nedenleri
    fair: bool = False                                 # adil dağılım sıralaması kullanıldı mı

    @property
    def empty(self) -> bool:
        return not self.candidates


def sort_key(c: Candidate):
    """Puanlılar önce, puan büyükten küçüğe; eşitlikte izinci, sonra ilişki gücü, sonra ad."""
    return (c.score is None, -(c.score or 0), not c.is_relief, -c.relation, c.name)


def fair_sort_key(c: Candidate, min_score: int):
    """Adil dağılım: düşük puanlılar sona; kalanlar bu ayki saati AZ olandan çoğa; eşitlikte normal sıra."""
    low = c.score is not None and c.score < min_score
    return (low, c.month_hours, c.score is None, -(c.score or 0), not c.is_relief, -c.relation, c.name)


def suggest(ship_id: int, d: date, ctx: Context, exclude_ids=(), limit: Optional[int] = None,
            fair: Optional[bool] = None) -> SuggestionResult:
    limit = limit or ctx.rules.suggestion_limit
    fair = (ctx.rules.fair_distribution == 1) if fair is None else fair
    ship = ctx.ships[ship_id]
    candidates, rejected, notes = [], [], []
    for p in ctx.people.values():
        if p.id in exclude_ids:
            continue
        ev: Evaluation = evaluate(p, ship, d, ctx)
        if not ev.eligible:
            if ev.reasons and ev.reasons[0].code not in ("ROL", "PASIF"):
                rejected.append(ev)
            continue
        blocked, reason, score = decide(p.role, ctx.person_scores.get(p.id, {}), p.id in ctx.vetoed_ids)
        if blocked:
            notes.append((p.name, reason))
            continue
        candidates.append(Candidate(
            person_id=p.id, name=p.name, score=score, is_relief=p.status == STATUS_RELIEF,
            relation=relation_strength(p, ship, ctx), warnings=ev.warnings + flag_warnings(p.id, ctx),
            month_hours=month_summary(p, d.year, d.month, ctx)["normal_hours"]))
    if fair:
        min_score = ctx.rules.fair_min_score
        candidates.sort(key=lambda c: fair_sort_key(c, min_score))
    else:
        candidates.sort(key=sort_key)
    chosen, rest = candidates[:limit], candidates[limit:]
    for c in rest:
        shown = f"{c.score:.2f}" if c.score is not None else "yok"
        notes.append((c.name, f"En uygun {limit} aday arasında değil (puan: {shown})"))
    return SuggestionResult(candidates=chosen, rejected=rejected, notes=notes, fair=fair)
