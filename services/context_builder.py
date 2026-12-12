"""Veritabanı satırlarını core/ modellerine çevirir ve Context kurar."""
from __future__ import annotations
from core.scoring import ORDER

import json
from datetime import date

from core.holidays_tr import HolidayCalendar
from core.models import Assignment, Context, Leave, Opinion, Person, Ship, PersonFlag
from core.settings import Rules, rules_from_dict


def _d(v) -> date:
    return v if isinstance(v, date) else date.fromisoformat(str(v)[:10])


def to_person(r: dict) -> Person:
    return Person(id=r["id"], name=r["full_name"], role=r["role"], status=r["status"],
                  shift_days=tuple(r.get("shift_days") or ()), weekly_off=r.get("weekly_off"),
                  ship_id=r.get("ship_id"), yard_days=tuple(r.get("yard_days") or ()),
                  yard_ship_id=r.get("yard_ship_id"), active=r.get("active", True),
                  weekday_ships=tuple((int(x["weekday"]), int(x["ship_id"]))
                                      for x in (r.get("weekday_ships") or []) if x.get("ship_id") is not None))


def load_rules(repo) -> Rules:
    """Kayıtlı ayarlar; tablo yoksa veya boşsa varsayılanlar."""
    return rules_from_dict(repo.settings())


def load_calendar(repo) -> HolidayCalendar:
    """Önce veritabanındaki takvim; boşsa config/holidays.json dosyası."""
    rows = repo.holidays()
    if rows:
        return HolidayCalendar.from_rows(rows)
    return HolidayCalendar.from_file()


def holidays_file_entries() -> list:
    """config/holidays.json içindeki kayıtlar (veritabanına aktarmak için)."""
    from core.holidays_tr import DEFAULT_PATH
    return json.loads(DEFAULT_PATH.read_text(encoding="utf-8"))["holidays"]


def build_context(repo, calendar: HolidayCalendar, rules: Rules | None = None) -> Context:
    ship_machines: dict = {}
    for r in repo.ship_machines():
        ship_machines.setdefault(r["ship_id"], set()).add(r["machine_type_id"])
    history: dict = {}
    for r in repo.history():
        history.setdefault(r["personnel_id"], set()).add(r["ship_id"])
    return Context(
        people={r["id"]: to_person(r) for r in repo.personnel()},
        ships={r["id"]: Ship(r["id"], r["name"], r["in_shipyard"], r.get("decision_maker"), r.get("required_oilers"))
               for r in repo.ships()},
        calendar=calendar,
        leaves=[Leave(r["personnel_id"], _d(r["start_date"]), _d(r["end_date"]), r["leave_type"])
                for r in repo.leaves()],
        opinions=[Opinion(r["evaluator_id"], r["oiler_id"], r.get("score"), r["veto"], r.get("reason", ""))
                  for r in repo.opinions()],
        assignments=[Assignment(r["personnel_id"], r["ship_id"], _d(r["work_date"]))
                     for r in repo.assignments()],
        person_scores={r["person_id"]: {k: r.get(k) for k in ORDER if r.get(k) is not None}
                       for r in repo.manager_scores()},
        vetoed_ids={r["person_id"] for r in repo.vetoes() if r.get("active", True)},
        person_flags=[PersonFlag(r["person_id"], r.get("against_person_id"), r.get("flagger_username", ""),
                                 r.get("note", ""), True) for r in repo.person_flags() if r.get("active", True)],
        ship_machines=ship_machines,
        history=history,
        rules=rules or load_rules(repo),
    )
