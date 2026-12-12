"""Öneri kuralları. Her kural ayrı bir fonksiyondur ve ayrı test edilir.

Bir kural uygunsuzluk varsa Reason döndürür, uygunsa None.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Optional

from .constants import FIXED_LIKE
from .constants import (
    DAY_AREFE,
    DAY_BAYRAM, ROLE_CAPTAIN, ROLE_ENGINEER, ROLE_OILER, STATUS_YARD_DAY, WEEKDAYS,
)
from .hours import month_summary
from .models import Context, Person, Ship
from .schedule import is_on_leave, month_bounds, week_bounds, weekly_shift_count, worked_dates
from .settings import DEFAULT_RULES


@dataclass(frozen=True)
class Reason:
    code: str
    text: str


@dataclass
class Evaluation:
    person: Person
    reasons: list = field(default_factory=list)   # uygunsuzluk nedenleri
    warnings: list = field(default_factory=list)  # engellemeyen uyarılar

    @property
    def eligible(self) -> bool:
        return not self.reasons


# ---------- tek tek kurallar ----------

def rule_role_and_active(p: Person) -> Optional[Reason]:
    if p.role != ROLE_OILER:
        return Reason("ROL", "Yalnızca yağcılar önerilir")
    if not p.active:
        return Reason("PASIF", "Personel aktif değil")
    return None


def rule_not_yard_day(p: Person) -> Optional[Reason]:
    if p.status == STATUS_YARD_DAY:
        return Reason("TERSANE_8_5", "Tersane 8-5 personeline öneri ile vardiya verilmez")
    return None


def rule_not_on_leave(p: Person, d: date, ctx: Context) -> Optional[Reason]:
    if is_on_leave(p.id, d, ctx):
        return Reason("IZINLI", "O gün izinli")
    return None


def rule_not_weekly_off(p: Person, d: date) -> Optional[Reason]:
    if p.weekly_off is not None and p.weekly_off == d.weekday():
        return Reason("HAFTALIK_IZIN", f"{WEEKDAYS[d.weekday()]} haftalık izin günü")
    return None


def rule_shift_day_for_fixed(p: Person, d: date) -> Optional[Reason]:
    """Yalnızca Sabit personel için: gün vardiya günlerinden biri olmalı. İzinci için aranmaz."""
    if p.status in FIXED_LIKE and d.weekday() not in p.shift_days:
        return Reason("VARDIYA_GUNU_DEGIL", "O gün vardiya günü değil (hafta izinli)")
    return None


def rule_not_busy(worked: set, d: date) -> Optional[Reason]:
    if d in worked:
        return Reason("BASKA_VARDIYA", "O gün zaten bir gemide/tersanede vardiyası var")
    return None


def rule_not_exit_day(worked: set, d: date) -> Optional[Reason]:
    if (d - timedelta(days=1)) in worked:
        return Reason("VARDIYA_CIKISI", "Önceki gün vardiya yaptığı için bugün vardiya çıkışında")
    return None


def relation_strength(p: Person, ship: Ship, ctx: Context) -> int:
    """2 = bu gemide çalışmış, 1 = aynı makine tipini kullanan gemide çalışmış, 0 = ilişki yok."""
    past = set(ctx.history.get(p.id, set())) | p.all_ship_ids()
    if ship.id in past:
        return 2
    target = ctx.ship_machines.get(ship.id, set())
    if target and any(ctx.ship_machines.get(s, set()) & target for s in past):
        return 1
    return 0


def rule_experience(p: Person, ship: Ship, ctx: Context) -> Optional[Reason]:
    if relation_strength(p, ship, ctx) == 0:
        return Reason("GECMIS_YOK", "Bu gemide veya aynı makine tipinde çalışmamış")
    return None


def ship_evaluators(ship: Ship, ctx: Context) -> list:
    return [p for p in ctx.people.values()
            if p.serves_ship(ship.id) and p.role in (ROLE_ENGINEER, ROLE_CAPTAIN) and p.active]


def veto_split(oiler_id: int, ship: Ship, ctx: Context) -> tuple:
    """(engelleyici vetolar, engellemeyen vetolar) döndürür.

    Gemiye göre karar verici (Kaptan/Çarkçı) seçiliyse yalnızca onun vetosu engeller.
    Seçilmemişse her iki taraftan gelen veto engeller (güvenli varsayılan).
    """
    # Yalnızca bu yağcının vetolarına bakılır (tüm kişiler taranmaz); sonuç ship_evaluators ile aynıdır.
    ev = {}
    vetoes = []
    for o in ctx.opinions:
        if o.oiler_id != oiler_id or not o.veto:
            continue
        e = ctx.people.get(o.evaluator_id)
        if e is not None and e.serves_ship(ship.id) and e.role in (ROLE_ENGINEER, ROLE_CAPTAIN) and e.active:
            ev[e.id] = e
            vetoes.append(o)
    if ship.decision_maker:
        blocking = [o for o in vetoes if ev[o.evaluator_id].role == ship.decision_maker]
    else:
        blocking = vetoes
    others = [o for o in vetoes if o not in blocking]
    return blocking, others


def rule_no_veto(p: Person, ship: Ship, ctx: Context) -> Optional[Reason]:
    blocking, _ = veto_split(p.id, ship, ctx)
    if blocking:
        return Reason("VETO", "Geminin karar vericisi istemiyorum dedi")
    return None


def rule_weekly_limit(worked: set, d: date, limit: int = DEFAULT_RULES.max_weekly_shifts) -> Optional[Reason]:
    if weekly_shift_count(worked, d) >= limit:
        return Reason("HAFTALIK_LIMIT", f"Bu hafta {limit} vardiyaya ulaştı")
    return None


def rule_monthly_capacity(p: Person, d: date, ctx: Context) -> Optional[Reason]:
    """Bayram ve arefe günü saatleri kapasiteye sayılmaz (ayrı kalem)."""
    added = 0 if ctx.calendar.day_type(d) in (DAY_BAYRAM, DAY_AREFE) else ctx.rules.shift_hours
    summary = month_summary(p, d.year, d.month, ctx)
    if summary["normal_hours"] + added > ctx.rules.monthly_capacity:
        return Reason("AYLIK_KAPASITE",
                      f"Aylık {ctx.rules.monthly_capacity} saat kapasitesi aşılır "
                      f"(şu an {summary['normal_hours']} saat)")
    return None


# ---------- birleşik değerlendirme ----------

def evaluate(p: Person, ship: Ship, d: date, ctx: Context) -> Evaluation:
    """Tüm kuralları çalıştırır; neden elendiğini tam listeler."""
    ev = Evaluation(person=p)
    first = rule_role_and_active(p)
    if first:
        ev.reasons.append(first)
        return ev

    first_m, last_m = month_bounds(d.year, d.month)
    _, sunday = week_bounds(d)
    start = min(first_m, week_bounds(d)[0]) - timedelta(days=1)
    worked = worked_dates(p, ctx, start, max(last_m, sunday))

    checks = [
        rule_not_yard_day(p),
        rule_not_on_leave(p, d, ctx),
        rule_not_weekly_off(p, d),
        rule_shift_day_for_fixed(p, d),
        rule_not_busy(worked, d),
        rule_not_exit_day(worked, d),
        rule_experience(p, ship, ctx),
        rule_no_veto(p, ship, ctx),
        rule_weekly_limit(worked, d, ctx.rules.max_weekly_shifts),
        rule_monthly_capacity(p, d, ctx),
    ]
    ev.reasons = [c for c in checks if c]
    _, others = veto_split(p.id, ship, ctx)
    for o in others:
        who = ctx.people[o.evaluator_id].name
        ev.warnings.append(f"{who} istemiyorum dedi (karar verici olmadığı için engellemez)")
    return ev
