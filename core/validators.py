"""Giriş doğrulama: büyük harf kuralı, vardiya günü kuralları, izin tarihleri."""
from __future__ import annotations

from datetime import date

from .constants import MAX_SHIFT_DAYS
from .errors import ValidationError

_TR_UPPER = str.maketrans({"i": "İ", "ı": "I"})


def upper_tr(text: str) -> str:
    """Türkçe kurallarına göre büyük harfe çevirir (i→İ, ı→I) ve boşlukları düzenler."""
    return " ".join((text or "").split()).translate(_TR_UPPER).upper()


def is_upper_tr(text: str) -> bool:
    return text == upper_tr(text)


def validate_name(raw: str) -> str:
    """Ad soyadı doğrular ve BÜYÜK HARF olarak döndürür."""
    name = upper_tr(raw)
    if len(name) < 3 or " " not in name:
        raise ValidationError("Ad ve soyad birlikte girilmelidir.")
    if not all(ch.isalpha() or ch in " .'-" for ch in name):
        raise ValidationError("Ad soyad yalnızca harf içerebilir.")
    return name


def validate_shift_days(days) -> tuple:
    """En fazla 3 gün; ardışık iki gün olamaz (Pazar-Pazartesi de ardışıktır)."""
    days = tuple(sorted(set(days)))
    if any(d not in range(7) for d in days):
        raise ValidationError("Geçersiz gün seçimi.")
    if len(days) > MAX_SHIFT_DAYS:
        raise ValidationError(f"En fazla {MAX_SHIFT_DAYS} vardiya günü seçilebilir.")
    for d in days:
        if (d + 1) % 7 in days:
            raise ValidationError("Ardışık iki gün vardiya günü olarak seçilemez.")
    return days


def validate_weekly_off(off, shift_days) -> int:
    if off is None or off not in range(7):
        raise ValidationError("Haftalık izin günü seçilmelidir.")
    if off in shift_days:
        raise ValidationError("Haftalık izin günü, vardiya günlerinden biri olamaz.")
    return off


def validate_yard_days(days, weekly_off) -> tuple:
    days = tuple(sorted(set(days)))
    if not days:
        raise ValidationError("Tersane günleri seçilmelidir.")
    if weekly_off in days:
        raise ValidationError("Haftalık izin günü, tersane günlerinden biri olamaz.")
    return days


def leave_day_count(start: date, end: date) -> int:
    """Başlangıç ve bitiş dahil gün sayısı (hafta sonu ve bayramlar dahil)."""
    return (end - start).days + 1


def validate_leave(start: date, end: date, return_date: date) -> int:
    if end < start:
        raise ValidationError("İzin bitişi, başlangıçtan önce olamaz.")
    if return_date <= end:
        raise ValidationError("İş başı tarihi, izin bitişinden sonra olmalıdır.")
    return leave_day_count(start, end)
