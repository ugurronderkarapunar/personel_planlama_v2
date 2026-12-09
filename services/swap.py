"""Vardiya takası: kuralları kontrol eder, uygunsa veritabanında uygular."""
from __future__ import annotations

from datetime import date

from core.errors import AppError
from core.models import Assignment
from core.swap import SwapCheck, check_swap
from services.context_builder import build_context


def _asg(row: dict) -> Assignment:
    return Assignment(row["personnel_id"], row["ship_id"], date.fromisoformat(str(row["work_date"])[:10]))


def preview_swap(repo, calendar, id1: int, id2: int) -> SwapCheck:
    rows = {r["id"]: r for r in repo.assignments()}
    ctx = build_context(repo, calendar)
    return check_swap(_asg(rows[id1]), _asg(rows[id2]), ctx)


def apply_swap(repo, calendar, id1: int, id2: int) -> None:
    rows = {r["id"]: r for r in repo.assignments()}
    ctx = build_context(repo, calendar)  # güncel veri ile yeniden doğrula
    chk = check_swap(_asg(rows[id1]), _asg(rows[id2]), ctx)
    if not chk.ok:
        raise AppError("ERR-PLN-008", "; ".join(chk.problems))
    repo.swap_assignments(rows[id1], rows[id2])
