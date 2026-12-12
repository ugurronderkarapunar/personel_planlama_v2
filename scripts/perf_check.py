"""Performans ölçümü: izin etkisi, öneri ve haftalık taslak için sentetik veriyle süre ölçer.

Kullanım:  python scripts/perf_check.py [kişi_sayısı] [gemi_sayısı]
Veritabanına bağlanmaz; yalnızca hesap çekirdeğini ölçer.
"""
import random
import sys
import time
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.constants import ROLE_CAPTAIN, ROLE_OILER, STATUS_FIXED  # noqa: E402
from core.holidays_tr import HolidayCalendar  # noqa: E402
from core.leave_impact import leave_impact  # noqa: E402
from core.models import Context, Opinion, Person, Ship  # noqa: E402
from core.overview import day_overview  # noqa: E402
from core.suggest import suggest  # noqa: E402
from core.week_draft import draft_period  # noqa: E402


def build(n_people: int, n_ships: int, seed: int = 7) -> Context:
    rnd = random.Random(seed)
    ships = {i: Ship(i, f"GEMI {i:02d}", required_oilers=2) for i in range(1, n_ships + 1)}
    people, opinions, history = {}, [], {}
    for pid in range(1, n_people + 1):
        if pid % 8 == 0:   # her 8 kişiden biri kaptan (değerlendirici)
            people[pid] = Person(pid, f"KAPTAN {pid}", ROLE_CAPTAIN, STATUS_FIXED,
                                 shift_days=(0, 1, 2, 3, 4), weekly_off=6, ship_id=rnd.randint(1, n_ships))
            continue
        sid = rnd.randint(1, n_ships)
        days = tuple(sorted(rnd.sample(range(6), 3)))
        people[pid] = Person(pid, f"YAGCI {pid}", ROLE_OILER, STATUS_FIXED if pid % 2 else "İzinci",
                             shift_days=days if pid % 2 else (), weekly_off=6,
                             ship_id=sid if pid % 2 else None)
        history[pid] = {sid, rnd.randint(1, n_ships)}
        for cap in (p for p in people if people[p].role == ROLE_CAPTAIN):
            opinions.append(Opinion(cap, pid, rnd.randint(1, 5)))
    return Context(people=people, ships=ships, calendar=HolidayCalendar(),
                   opinions=opinions, history=history)


def timed(label, fn):
    t0 = time.perf_counter()
    out = fn()
    print(f"{label:<44} {time.perf_counter() - t0:8.3f} sn")
    return out


def main():
    n_people = int(sys.argv[1]) if len(sys.argv) > 1 else 80
    n_ships = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    ctx = build(n_people, n_ships)
    start = date(2026, 12, 1)
    print(f"Veri: {n_people} kişi, {n_ships} gemi (gemi başına 2 yağcı gerekli)\n")

    timed("Günlük özet (tek gün)", lambda: day_overview(start, ctx))
    timed("Öneri (tek gün, tek gemi)", lambda: suggest(1, start, ctx, limit=5))
    timed("İzin etkisi (30 günlük izin)", lambda: leave_impact(1, start, start + timedelta(days=29), ctx))
    timed("Haftalık taslak (7 gün)", lambda: draft_period(ctx, start, start + timedelta(days=6)))
    timed("Haftalık taslak (30 gün)", lambda: draft_period(ctx, start, start + timedelta(days=29)))


if __name__ == "__main__":
    main()
