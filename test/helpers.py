"""Test yardımcıları: küçük bir gemi/personel dünyası kurar."""
from datetime import date

from core.holidays_tr import HolidayCalendar
from core.models import Context, Person, Ship

MON = date(2026, 6, 1)  # Pazartesi
assert MON.weekday() == 0


def day(offset: int) -> date:
    from datetime import timedelta
    return MON + timedelta(days=offset)


def person(id, name, role="Yağcı", status="İzinci", **kw):
    kw.setdefault("weekly_off", 6)
    return Person(id=id, name=name, role=role, status=status, **kw)


def make_ctx(people=(), ships=None, leaves=(), opinions=(), assignments=(),
             ship_machines=None, history=None, calendar=None, rules=None, **extra):
    ships = ships or [Ship(1, "GEMİ A"), Ship(2, "GEMİ B")]
    return Context(
        people={p.id: p for p in people},
        ships={s.id: s for s in ships},
        calendar=calendar or HolidayCalendar(),
        leaves=list(leaves), opinions=list(opinions), assignments=list(assignments),
        ship_machines=ship_machines or {}, history=history or {},
        **({'rules': rules} if rules else {}), **extra,
    )


def uniform(score: int) -> dict:
    """Tüm kriterlere aynı puanı veren yardımcı (eski tek-puanlı testler için)."""
    from core.scoring import ORDER
    return {k: score for k in ORDER}
