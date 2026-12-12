"""Puanlama: pörtföy sahibi her personeli 4 kriterde 1-5 puanlar; ağırlıklı ortalama öneriyi etkiler.

Kriterler:
- uyum:             çarkçı/kaptanla uyum (yalnızca yağcı, güverte lt., gemici; zabitanda yok)
- is_bilgisi:       iş bilgisi
- gelis_gidis:      işe geliş-gidiş saatleri
- portfoy_iliskisi: pörtföy sahibiyle ilişki (çok küçük ağırlık)

Eşik: ortalama 3'ün altındaysa kişi önerilmez. Veto varsa puan ne olursa olsun önerilmez.
Eksik kriterler varsa ortalama, puanı girilen kriterlerin ağırlıklarıyla hesaplanır.
"""
from __future__ import annotations

from typing import Optional

from .constants import ROLE_CAPTAIN, ROLE_ENGINEER

ORDER = ("uyum", "is_bilgisi", "gelis_gidis", "portfoy_iliskisi")
MIN_SCORE = 3.0

# Yüzdelik ağırlıklar. Zabitanda uyum yok; kalan üç kriter 100'e ölçeklenir (30/15/5 -> 60/30/10).
_OTHER = {"uyum": 50, "is_bilgisi": 30, "gelis_gidis": 15, "portfoy_iliskisi": 5}
_ZABITAN = {"is_bilgisi": 30, "gelis_gidis": 15, "portfoy_iliskisi": 5}


def weights(role: str) -> dict:
    """Role göre normalize edilmiş ağırlıklar (toplamı 1.0)."""
    raw = _ZABITAN if role in (ROLE_CAPTAIN, ROLE_ENGINEER) else _OTHER
    total = sum(raw.values())
    return {k: v / total for k, v in raw.items()}


def validate_criteria(criteria: dict) -> None:
    for key, value in criteria.items():
        if key not in ORDER:
            raise ValueError(f"Bilinmeyen kriter: {key}")
        if value is None:
            continue
        if not isinstance(value, int) or not 1 <= value <= 5:
            raise ValueError(f"Puan 1 ile 5 arasında tam sayı olmalı ({key}).")


def overall_score(role: str, criteria: dict) -> Optional[float]:
    """Ağırlıklı ortalama (1-5). Rolde geçerli olmayan kriterler yok sayılır; hiç puan yoksa None."""
    w = weights(role)
    parts = [(w[k], criteria[k]) for k in w if criteria.get(k) is not None]
    if not parts:
        return None
    total = sum(weight for weight, _ in parts)
    return round(sum(weight * value for weight, value in parts) / total, 2)


def decide(role: str, criteria: dict, vetoed: bool) -> tuple:
    """(engellendi_mi, neden, ortalama). Engelleyici durumda neden metni dolu gelir."""
    score = overall_score(role, criteria)
    if vetoed:
        return True, "Pörtföy sahibi tarafından veto edildi", score
    if score is not None and score < MIN_SCORE:
        return True, f"Ortalama puanı {score:.2f}; 3'ün altında olduğu için önerilmedi", score
    return False, "", score
