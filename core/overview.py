"""Günlük toplu görünüm: her gemide kim çalışıyor, kim izinli, kim atandı, kaç kişi eksik."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from typing import Optional

from .constants import FIXED_LIKE
from .constants import ROLE_OILER, STATUS_FIXED, STATUS_YARD_DAY, STATUS_YARD_WATCH
from .models import Context, Person, Ship
from .schedule import fixed_shift_dates, is_on_leave, worked_dates


@dataclass
class ShipDay:
    ship: Ship
    working: list = field(default_factory=list)   # [(Person, "Sabit" | "Nöbet")]
    absent: list = field(default_factory=list)    # bugün vardiyası olup izinde olanlar
    assigned: list = field(default_factory=list)  # öneriyle atananlar
    missing: int = 0                              # eksik kişi sayısı
    required: Optional[int] = None                # geminin gerektirdiği yağcı sayısı (tanımlıysa)
    oilers_present: int = 0                       # bugün gemide çalışan yağcı sayısı


@dataclass
class DayOverview:
    day: date
    ships: list
    exits: list = field(default_factory=list)      # [(Person, gemi adı)] vardiya çıkışındakiler
    yard_day: list = field(default_factory=list)   # Tersane 8-5 çalışanları
    on_leave: list = field(default_factory=list)   # bugün izinde olan herkes

    @property
    def total_missing(self) -> int:
        return sum(s.missing for s in self.ships)


def worked_ship_on(p: Person, d: date, ctx: Context):
    """Kişinin d gününde vardiya yaptığı geminin kimliği (yoksa None)."""
    for a in ctx.assignments:
        if a.person_id == p.id and a.work_date == d:
            return a.ship_id
    if d in fixed_shift_dates(p, d, d, ctx):
        return p.ship_for_weekday(d.weekday()) if p.status in FIXED_LIKE else p.yard_ship_id
    return None


def day_overview(d: date, ctx: Context) -> DayOverview:
    people = [p for p in ctx.people.values() if p.active]
    ships = []
    for ship in sorted(ctx.ships.values(), key=lambda s: s.name):
        sd = ShipDay(ship=ship)
        for p in people:
            if p.status in FIXED_LIKE and p.ship_for_weekday(d.weekday()) == ship.id and d.weekday() in p.shift_days:
                if is_on_leave(p.id, d, ctx):
                    sd.absent.append(p)
                else:
                    sd.working.append((p, "Sabit"))
            elif (p.status == STATUS_YARD_WATCH and p.yard_ship_id == ship.id
                  and d.weekday() in p.yard_days and not is_on_leave(p.id, d, ctx)):
                sd.working.append((p, "Nöbet"))
        sd.assigned = [ctx.people[a.person_id] for a in ctx.assignments
                       if a.ship_id == ship.id and a.work_date == d and a.person_id in ctx.people]
        sd.oilers_present = (sum(1 for p, _ in sd.working if p.role == ROLE_OILER)
                             + sum(1 for p in sd.assigned if p.role == ROLE_OILER))
        if ship.required_oilers:
            # Gemi için "en az N yağcı" tanımlıysa eksik, gereken ile mevcut yağcı farkıdır
            sd.required = ship.required_oilers
            sd.missing = max(0, ship.required_oilers - sd.oilers_present)
        else:
            sd.missing = max(0, len(sd.absent) - len(sd.assigned))
        ships.append(sd)

    exits = []
    for p in people:
        sid = worked_ship_on(p, d - timedelta(days=1), ctx)
        if sid is not None:
            exits.append((p, ctx.ships[sid].name if sid in ctx.ships else "—"))
    yard = [p for p in people if p.status == STATUS_YARD_DAY and d.weekday() in p.yard_days
            and not is_on_leave(p.id, d, ctx)]
    leave = [p for p in people if is_on_leave(p.id, d, ctx)]
    return DayOverview(day=d, ships=ships, exits=exits, yard_day=yard, on_leave=leave)


def whatsapp_text(ov: DayOverview) -> str:
    """Kopyalanıp mesajlaşma uygulamasına yapıştırılabilir kısa günlük liste."""
    from .constants import WEEKDAYS
    lines = [f"Vardiya listesi {ov.day:%d.%m.%Y} {WEEKDAYS[ov.day.weekday()]}"]
    for s in ov.ships:
        names = [p.name for p, _ in s.working] + [p.name + " (atandı)" for p in s.assigned]
        row = f"{s.ship.name}: " + (", ".join(names) if names else "—")
        if s.absent:
            row += " | İzinli: " + ", ".join(p.name for p in s.absent)
        if s.missing:
            row += f" | EKSİK: {s.missing}"
        lines.append(row)
    if ov.exits:
        lines.append("Vardiya çıkışı: " + ", ".join(p.name for p, _ in ov.exits))
    return "\n".join(lines)
