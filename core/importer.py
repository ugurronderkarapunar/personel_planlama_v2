"""Excel'den toplu personel yükleme: satırları doğrular, hataları satır numarasıyla raporlar."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .constants import (ROLE_OILER, ROLES, STATUS_FIXED, STATUS_GROUP, STATUS_RELIEF, STATUS_YARD_DAY,
                        STATUS_YARD_WATCH, STATUSES, WEEKDAYS)
from .errors import ValidationError
from .validators import (upper_tr, validate_name, validate_shift_days, validate_weekly_off,
                         validate_yard_days)

HEADERS = ["Ad Soyad", "Rol", "Durum", "Gemi", "Vardiya günleri", "Haftalık izin",
           "Tersane günleri", "Nöbet gemisi", "Geçmiş gemiler", "Gün-Gemi Planı"]

_ABBR = {"PZT": 0, "SAL": 1, "ÇAR": 2, "PER": 3, "CUM": 4, "CMT": 5, "PAZ": 6}
_DAY_LOOKUP = {**{upper_tr(n): i for i, n in enumerate(WEEKDAYS)}, **_ABBR}


@dataclass
class ImportItem:
    row_no: int
    data: dict
    history_ship_ids: list


@dataclass
class ImportResult:
    valid: list = field(default_factory=list)
    errors: list = field(default_factory=list)    # [(satır no, mesaj)]
    skipped: list = field(default_factory=list)   # [(satır no, mesaj)] zaten kayıtlı


def _split(text) -> list:
    return [t.strip() for t in str(text or "").replace(";", ",").split(",") if t.strip()]


def parse_days(text) -> list:
    out = []
    for token in _split(text):
        key = upper_tr(token)
        if key not in _DAY_LOOKUP:
            raise ValidationError(f"Bilinmeyen gün: '{token}' (Pazartesi, Salı, ... veya Pzt, Sal, ... yazın).")
        out.append(_DAY_LOOKUP[key])
    return out


def _choice(text, options, label):
    key = upper_tr(str(text or ""))
    for o in options:
        if upper_tr(o) == key:
            return o
    raise ValidationError(f"{label} geçersiz: '{text}' (şunlardan biri olmalı: {', '.join(options)}).")


def _ship(text, ships: dict, label):
    key = upper_tr(str(text or ""))
    if key not in ships:
        raise ValidationError(f"{label} bulunamadı: '{text}'. Önce Gemi ve makine sayfasından ekleyin.")
    return ships[key]


def _parse_plan(text, ships: dict) -> dict:
    """'Pazartesi=GEMİ A; Cuma=GEMİ B' -> {0: ship_id, 4: ship_id}. Ayraç olarak ';' kullanılır."""
    out = {}
    for part in str(text or "").split(";"):
        if not part.strip():
            continue
        if "=" not in part:
            raise ValidationError(f"Gün-Gemi Planı biçimi 'Pazartesi=GEMİ A; Cuma=GEMİ B' olmalı (hatalı: '{part.strip()}').")
        day_text, ship_text = part.split("=", 1)
        key = upper_tr(day_text.strip())
        if key not in _DAY_LOOKUP:
            raise ValidationError(f"Gün-Gemi Planı'nda bilinmeyen gün: '{day_text.strip()}'.")
        out[_DAY_LOOKUP[key]] = _ship(ship_text, ships, "Gün-Gemi Planı'ndaki gemi")
    return out


def _parse_one(row: dict, ships: dict) -> ImportItem:
    name = validate_name(row.get("Ad Soyad", ""))
    role = _choice(row.get("Rol", ""), ROLES, "Rol")
    status = _choice(row.get("Durum") or STATUS_FIXED, STATUSES, "Durum")
    if role != ROLE_OILER and status != STATUS_FIXED:
        raise ValidationError("Çarkçı ve kaptan için durum 'Sabit' olmalıdır.")
    ship_id = yard_ship = None
    shift, yard = (), ()
    weekday_ships = []
    if status == STATUS_FIXED:
        ship_id = _ship(row.get("Gemi"), ships, "Gemi")
        shift = validate_shift_days(parse_days(row.get("Vardiya günleri")))
        if not shift:
            raise ValidationError("Sabit personel için en az bir vardiya günü gerekir.")
    elif status == STATUS_GROUP:
        shift = validate_shift_days(parse_days(row.get("Vardiya günleri")))
        if not shift:
            raise ValidationError("Grupçu personel için en az bir vardiya günü gerekir.")
        plan = _parse_plan(row.get("Gün-Gemi Planı"), ships)
        missing = [WEEKDAYS[d] for d in shift if d not in plan]
        if missing:
            raise ValidationError("Grupçu için her vardiya gününün gemisi 'Gün-Gemi Planı' sütununda "
                                  f"yazılmalı; eksik: {', '.join(missing)}.")
        weekday_ships = [{"weekday": d, "ship_id": plan[d]} for d in shift]
        ship_id = plan[shift[0]]
    elif status == STATUS_RELIEF:
        if str(row.get("Gemi") or "").strip():
            ship_id = _ship(row.get("Gemi"), ships, "Gemi")
    off_days = parse_days(row.get("Haftalık izin"))
    if len(off_days) != 1:
        raise ValidationError("Haftalık izin için tam olarak 1 gün yazılmalıdır.")
    off = validate_weekly_off(off_days[0], shift)
    if status in (STATUS_YARD_DAY, STATUS_YARD_WATCH):
        yard = validate_yard_days(parse_days(row.get("Tersane günleri")), off)
        if status == STATUS_YARD_WATCH:
            yard_ship = _ship(row.get("Nöbet gemisi"), ships, "Nöbet gemisi")
    history = []
    if role == ROLE_OILER:
        history = [_ship(t, ships, "Geçmiş gemi") for t in _split(row.get("Geçmiş gemiler"))]
    data = {"full_name": name, "role": role, "status": status, "shift_days": list(shift),
            "weekly_off": off, "ship_id": ship_id, "yard_days": list(yard),
            "yard_ship_id": yard_ship, "active": True}
    if status == STATUS_GROUP:
        data["weekday_ships"] = weekday_ships
    return ImportItem(0, data, history)


def parse_rows(rows: list, ships_by_name: dict, existing_names) -> ImportResult:
    """rows: [{'Ad Soyad': ..., ...}]. ships_by_name: {BÜYÜK AD: id}. Satır numarası Excel'deki gibi (başlık=1)."""
    ships = {upper_tr(k): v for k, v in ships_by_name.items()}
    seen = {upper_tr(n) for n in existing_names}
    res = ImportResult()
    for i, row in enumerate(rows, start=2):
        try:
            item = _parse_one(row, ships)
        except ValidationError as exc:
            res.errors.append((i, exc.message))
            continue
        item.row_no = i
        if item.data["full_name"] in seen:
            res.skipped.append((i, f"{item.data['full_name']} zaten kayıtlı, atlandı."))
            continue
        seen.add(item.data["full_name"])
        res.valid.append(item)
    return res


# ---------------- Gemi toplu yükleme ----------------
SHIP_HEADERS = ["Gemi Adı", "Makine Tipi"]


def ship_key(text) -> str:
    """Gemi ve makine adlarını eşleştirmek için anahtar (Türkçe büyük/küçük harf duyarsız)."""
    return upper_tr(str(text or "")).replace("İ", "I")


@dataclass
class ShipItem:
    name: str
    machines: list
    line: int


@dataclass
class ShipImportResult:
    items: list = field(default_factory=list)
    errors: list = field(default_factory=list)


def parse_ship_rows(rows: list) -> ShipImportResult:
    """rows: services.imports.read_ship_xlsx çıktısı. Aynı gemi birden çok satırda olabilir; makineleri birleşir."""
    res = ShipImportResult()
    by_key: dict = {}
    for i, row in enumerate(rows, start=2):  # 1. satır başlık
        name = upper_tr(str(row.get("Gemi Adı") or ""))
        if not name:
            res.errors.append(f"Satır {i}: Gemi adı boş.")
            continue
        machines = [upper_tr(m) for m in re.split(r"[,;]", str(row.get("Makine Tipi") or "")) if m.strip()]
        key = ship_key(name)
        if key not in by_key:
            by_key[key] = ShipItem(name, [], i)
            res.items.append(by_key[key])
        for m in machines:
            if m not in by_key[key].machines:
                by_key[key].machines.append(m)
    if not res.items and not res.errors:
        res.errors.append("Dosyada gemi satırı bulunamadı.")
    return res
