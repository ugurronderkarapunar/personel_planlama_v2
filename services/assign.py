"""Öneriden seçilen kişiyi atar. Kaydetmeden önce kurallar yeniden doğrulanır."""
from __future__ import annotations

from datetime import date, timedelta

from core.errors import AppError
from core.rules import evaluate
from services.context_builder import build_context


def assign_person(repo, calendar, person_id: int, ship_id: int, d: date, replaced_person_id=None) -> date:
    """Atamayı kaydeder; vardiya çıkışı gününü (ertesi gün) döndürür."""
    ctx = build_context(repo, calendar)  # güncel veri: başka biri araya girmiş olabilir
    ev = evaluate(ctx.people[person_id], ctx.ships[ship_id], d, ctx)
    if not ev.eligible:
        raise AppError("ERR-PLN-008", "; ".join(r.text for r in ev.reasons))
    repo.add_assignment(person_id, ship_id, d, replaced_person_id)
    return d + timedelta(days=1)
