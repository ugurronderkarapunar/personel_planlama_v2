"""Şifre özeti (hash). Şifreler asla açık metin saklanmaz.

Biçim: pbkdf2$<iterasyon>$<tuz hex>$<özet hex>  (PBKDF2-HMAC-SHA256, standart kütüphane)
"""
import hashlib
import hmac
import os
from typing import Optional

ITERATIONS = 200_000
MIN_LENGTH = 4


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)
    return f"pbkdf2${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        scheme, iterations, salt_hex, digest_hex = (stored or "").split("$")
        if scheme != "pbkdf2":
            return False
        digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), int(iterations))
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(digest.hex(), digest_hex)


def check_password_strength(password: str) -> Optional[str]:
    """Geçerliyse None, değilse hata metni. Kural: en az 4 karakter; büyük-küçük harf duyarlıdır."""
    if len(password or "") < MIN_LENGTH:
        return f"Şifre en az {MIN_LENGTH} karakter olmalı (büyük-küçük harf duyarlıdır)."
    return None
