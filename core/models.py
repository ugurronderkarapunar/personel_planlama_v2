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
    weekday_ships: tuple = ()       # grupçu: ((gün, gemi_id), ...) o gün ana gemi yerine bu gemide çalışır
    active: bool = True

    def ship_for_weekday(self, weekday: int) -> Optional[int]:
        """Sabit personelin verilen haftanın gününde çalışacağı gemi (grupçu değilse ana gemi)."""
        for wd, sid in self.weekday_ships:
            if wd == weekday:
                return sid
        return self.ship_id

    def serves_ship(self, ship_id: int) -> bool:
        """Kişi bu gemiye ana gemisi veya grupçu gün-gemisi olarak bağlı mı? (küme kurmadan, hızlı)"""
        return self.ship_id == ship_id or any(sid == ship_id for _, sid in self.weekday_ships)

    def all_ship_ids(self) -> set:
        """Ana gemi ve grupçu gün gemileri (ilişki ve değerlendirme için)."""
        return {self.ship_id, *(sid for _, sid in self.weekday_ships)} - {None}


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


@dataclass(frozen=True)
class PersonFlag:
    """Yönetici tarafından işaretlenen sorun. Yalnızca UYARI verir; adayı elemez, puanı değiştirmez."""
    person_id: int
    against_person_id: Optional[int]   # sorun yaşanan amir (personel); bilinmiyorsa None
    flagger_user: str                  # işaretleyen yönetici (kullanıcı adı)
    note: str = ""
    active: bool = True


@dataclass
class Context:
    """Kuralların ihtiyaç duyduğu tüm veri (tek seferde yüklenir)."""

    people: dict
    ships: dict
    calendar: HolidayCalendar
    leaves: list = field(default_factory=list)
    opinions: list = field(default_factory=list)
    person_scores: dict = field(default_factory=dict)    # person_id -> {kriter: 1-5} (pörtföy sahibi girer)
    vetoed_ids: set = field(default_factory=set)         # pörtföy sahibinin vetoladığı personel (önerilmez)
    person_flags: list = field(default_factory=list)     # [PersonFlag] sorun uyarıları
    assignments: list = field(default_factory=list)
    ship_machines: dict = field(default_factory=dict)  # ship_id -> {machine_type_id}
    history: dict = field(default_factory=dict)        # person_id -> {ship_id}
    rules: Rules = DEFAULT_RULES                       # ayarlanabilir kurallar
