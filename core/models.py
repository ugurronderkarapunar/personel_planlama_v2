"""Saf veri modelleri. Veritabanından bağımsızdır; kurallar bunlar üzerinde çalışır."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from .holidays_tr import HolidayCalendar
from .settings import DEFAULT_RULES, Rules


@dataclass(frozen=True)
class Person:
    id: int
    name: str
    role: str
    status: str
    shift_days: tuple = ()          # Sabit personelin vardiya günleri (0=Pzt)
    weekly_off: Optional[int] = None
    ship_id: Optional[int] = None   # mevcut gemi
    yard_days: tuple = ()           # Tersane 8-5 / Nöbet günleri
    yard_ship_id: Optional[int] = None  # Nöbet tutulan gemi
    active: bool = True


@dataclass(frozen=True)
class Ship:
    id: int
    name: str
    in_shipyard: bool = False
    decision_maker: Optional[str] = None  # "Kaptan" | "Çarkçı" | None
    required_oilers: Optional[int] = None  # vardiya gününde gereken en az yağcı (None = belirtilmedi)


@dataclass(frozen=True)
class Leave:
    person_id: int
    start: date
    end: date
    leave_type: str = "Yıllık"


@dataclass(frozen=True)
class Opinion:
    evaluator_id: int
    oiler_id: int
    score: Optional[int] = None
    veto: bool = False
    reason: str = ""


@dataclass(frozen=True)
class Assignment:
    person_id: int
    ship_id: int
    work_date: date


@dataclass
class Context:
    """Kuralların ihtiyaç duyduğu tüm veri (tek seferde yüklenir)."""

    people: dict
    ships: dict
    calendar: HolidayCalendar
    leaves: list = field(default_factory=list)
    opinions: list = field(default_factory=list)
    assignments: list = field(default_factory=list)
    ship_machines: dict = field(default_factory=dict)  # ship_id -> {machine_type_id}
    history: dict = field(default_factory=dict)        # person_id -> {ship_id}
    rules: Rules = DEFAULT_RULES                       # ayarlanabilir kurallar
