"""E-posta ile şifre sıfırlama kodu: 4 haneli, 10 dakika geçerli, en fazla 5 yanlış deneme."""
import hashlib
import secrets
from datetime import datetime, timedelta
from typing import Tuple

CODE_TTL_MINUTES = 10
MAX_CODE_TRIES = 5


def _digest(code: str) -> str:
    return hashlib.sha256(f"kod:{code}".encode("utf-8")).hexdigest()


def make_code(now: datetime) -> Tuple[str, str, datetime]:
    """(düz kod — yalnızca e-postayla gönderilir, özet, son geçerlilik)."""
    code = f"{secrets.randbelow(10000):04d}"
    return code, _digest(code), now + timedelta(minutes=CODE_TTL_MINUTES)


def verify_code(code: str, digest: str, expires_at: datetime, now: datetime, tries: int) -> Tuple[bool, str]:
    if tries >= MAX_CODE_TRIES:
        return False, "Çok fazla yanlış deneme. Lütfen yeni kod isteyin."
    if now > expires_at:
        return False, "Kodun süresi doldu. Lütfen yeni kod isteyin."
    if not secrets.compare_digest(_digest((code or "").strip()), digest or ""):
        left = MAX_CODE_TRIES - tries - 1
        return False, f"Kod hatalı. Kalan deneme hakkı: {left}"
    return True, ""
