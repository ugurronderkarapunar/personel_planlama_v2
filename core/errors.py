"""Hata kodları ve loglama.

Her hata türünün benzersiz bir kodu vardır. Her oluşumun ayrıca kısa bir 'ref' numarası olur.
Kayıt: logs/errors.log (JSON satırları) + isteğe bağlı sink (Supabase error_logs tablosu).
"""
from __future__ import annotations

import json
import sys
import traceback
import uuid
from datetime import datetime
from pathlib import Path
from typing import Callable, Optional

LOG_FILE = Path(__file__).resolve().parent.parent / "logs" / "errors.log"

ERROR_CODES = {
    "ERR-PLN-001": "Veritabanı bağlantısı kurulamadı",
    "ERR-PLN-002": "Kayıtlar okunamadı",
    "ERR-PLN-003": "Kayıt yazılamadı veya silinemedi",
    "ERR-PLN-004": "Geçersiz giriş (doğrulama hatası)",
    "ERR-PLN-005": "Bayram takvimi okunamadı",
    "ERR-PLN-006": "Öneri için uygun aday yok",
    "ERR-PLN-007": "Öneri hesaplanamadı",
    "ERR-PLN-008": "Atama kuralları ihlal edildiği için kaydedilemedi",
    "ERR-PLN-009": "Saat hesabı yapılamadı",
    "ERR-PLN-010": "Beklenmeyen hata",
    "ERR-PLN-011": "Yedek alınamadı",
}

_sink: Optional[Callable[[dict], None]] = None


def configure_sink(fn: Optional[Callable[[dict], None]]) -> None:
    """Hata kayıtlarının ek olarak gönderileceği fonksiyon (ör. Supabase)."""
    global _sink
    _sink = fn


class AppError(Exception):
    """Kodlu uygulama hatası."""

    def __init__(self, code: str, detail: str = ""):
        if code not in ERROR_CODES:
            code = "ERR-PLN-010"
        self.code = code
        self.detail = detail
        super().__init__(f"{code}: {ERROR_CODES[code]}. {detail}".strip())


class ValidationError(AppError):
    """Kullanıcı girişi geçersiz. Mesaj kullanıcıya olduğu gibi gösterilir."""

    def __init__(self, message: str):
        super().__init__("ERR-PLN-004", message)
        self.message = message


def log_error(code: str, detail: str = "", exc: Optional[BaseException] = None) -> str:
    """Hatayı kaydeder ve kısa 'ref' numarasını döndürür."""
    if code not in ERROR_CODES:
        code = "ERR-PLN-010"
    ref = uuid.uuid4().hex[:6]
    entry = {
        "time": datetime.now().isoformat(timespec="seconds"),
        "code": code,
        "ref": ref,
        "message": ERROR_CODES[code],
        "detail": detail,
        "trace": "".join(traceback.format_exception(exc)) if exc else "",
    }
    # Streamlit Cloud'da "Manage app" log ekranında görünsün diye stderr'e de yazılır
    print("PLN-HATA " + json.dumps(entry, ensure_ascii=False), file=sys.stderr, flush=True)
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass  # Log yazılamıyorsa uygulama çalışmaya devam eder
    if _sink is not None:
        try:
            _sink(entry)
        except Exception:  # noqa: BLE001 - loglama asla uygulamayı düşürmemeli
            pass
    return ref
