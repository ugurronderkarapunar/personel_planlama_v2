"""Kaba kuvvet koruması: 5 hatalı denemeden sonra 5 dakika kilit. Saf fonksiyonlar (zaman dışarıdan verilir)."""
from datetime import datetime, timedelta
from typing import Optional, Tuple

MAX_ATTEMPTS = 5
LOCK_MINUTES = 5


def is_locked(locked_until: Optional[datetime], now: datetime) -> bool:
    return locked_until is not None and now < locked_until


def remaining_attempts(failed_count: int) -> int:
    return max(0, MAX_ATTEMPTS - failed_count)


def after_failure(failed_count: int, now: datetime, locked_until: Optional[datetime]) -> Tuple[int, Optional[datetime]]:
    """Hatalı denemeden sonra (yeni_sayac, kilit_bitişi). Eşiğe ulaşılınca sayaç sıfırlanır ve kilit konur."""
    count = failed_count + 1
    if count >= MAX_ATTEMPTS:
        return 0, now + timedelta(minutes=LOCK_MINUTES)
    return count, locked_until


def after_success() -> Tuple[int, None]:
    return 0, None
