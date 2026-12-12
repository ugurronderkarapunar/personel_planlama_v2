"""Hesap akışı: isimle giriş, ilk girişte şifre belirleme, kilit, e-posta ile sıfırlama. Arayüzden bağımsız."""
import re
from datetime import datetime
from typing import Callable, Optional, Tuple

from core.access import validate_scopes
from services.auth import check_password_strength, hash_password, verify_password
from services.lockout import after_failure, after_success, is_locked, remaining_attempts
from services.reset import make_code, verify_code

FIRST_LOGIN = "FIRST_LOGIN"
LOGIN_FAILED = "Şifre hatalı."
SenderFn = Callable[[str, str, str], None]   # (alıcı, konu, metin)


def _dt(value) -> Optional[datetime]:
    if value is None or value == "":
        return None
    return value if isinstance(value, datetime) else datetime.fromisoformat(str(value))


def _iso(value: Optional[datetime]) -> Optional[str]:
    return value.isoformat() if value else None


def authenticate(repo, username: str, password: str, now: datetime) -> Tuple[Optional[dict], str]:
    """(kullanıcı, mesaj). Mesaj: '' başarı; FIRST_LOGIN ilk giriş; diğerleri hata metni."""
    row = repo.user_by_username(username)
    if row is None or not row.get("active", True):
        return None, LOGIN_FAILED
    locked_until = _dt(row.get("locked_until"))
    if is_locked(locked_until, now):
        minutes = max(1, int((locked_until - now).total_seconds() // 60) + 1)
        return None, f"Çok fazla hatalı deneme. Hesap {minutes} dakika kilitli."
    if not row.get("password_hash"):
        return row, FIRST_LOGIN
    if verify_password(password, row["password_hash"]):
        count, locked = after_success()
        repo.update_user(row["id"], {"failed_attempts": count, "locked_until": _iso(locked)})
        return row, ""
    count, locked = after_failure(int(row.get("failed_attempts") or 0), now, locked_until)
    repo.update_user(row["id"], {"failed_attempts": count, "locked_until": _iso(locked)})
    if locked:
        return None, "Çok fazla hatalı deneme. Hesap 5 dakika kilitli."
    return None, f"{LOGIN_FAILED} Kalan deneme hakkı: {remaining_attempts(count)}"


def create_account(repo, username: str, display_name: str, email: str, manages, views,
                   is_admin: bool = False) -> dict:
    """Yeni hesap. Şifre yoktur; kullanıcı ilk girişte kendi şifresini belirler."""
    name = (username or "").strip().lower()
    if not name:
        raise ValueError("Kullanıcı adı boş olamaz.")
    if repo.user_by_username(name) is not None:
        raise ValueError("Bu kullanıcı adı zaten var.")
    errors = validate_scopes(manages, views)
    if errors:
        raise ValueError(" ".join(errors))
    return repo.add_user({
        "username": name, "display_name": (display_name or name).strip(), "email": (email or "").strip(),
        "password_hash": None, "manages": list(manages), "views": list(views), "is_admin": bool(is_admin),
        "active": True, "failed_attempts": 0, "locked_until": None,
    })


def set_password(repo, user_id, new_password: str) -> None:
    weak = check_password_strength(new_password)
    if weak:
        raise ValueError(weak)
    repo.update_user(user_id, {"password_hash": hash_password(new_password), "failed_attempts": 0,
                               "locked_until": None, "reset_digest": None, "reset_expires": None,
                               "reset_tries": 0, "reset_verified": False})


def request_reset(repo, sender: SenderFn, username: str, now: datetime) -> None:
    row = repo.user_by_username(username)
    if row is None or not row.get("active", True):
        raise ValueError("Hesap bulunamadı.")
    if not (row.get("email") or "").strip():
        raise ValueError("Bu hesapta e-posta adresi tanımlı değil; yöneticiden sıfırlama isteyin.")
    code, digest, expires = make_code(now)
    repo.update_user(row["id"], {"reset_digest": digest, "reset_expires": _iso(expires), "reset_tries": 0,
                                 "reset_verified": False})
    sender(row["email"], "Şifre sıfırlama kodu",
           f"{row.get('display_name') or row['username']}, şifre sıfırlama kodunuz: {code}\n"
           f"Kod 10 dakika geçerlidir. Bu isteği siz yapmadıysanız bu e-postayı yok sayın.")


def verify_reset_code(repo, username: str, code: str, now: datetime) -> Tuple[bool, str]:
    row = repo.user_by_username(username)
    if row is None or not row.get("reset_digest"):
        return False, "Önce şifre sıfırlama kodu isteyin."
    ok, msg = verify_code(code, row["reset_digest"], _dt(row["reset_expires"]), now,
                          tries=int(row.get("reset_tries") or 0))
    if ok:
        repo.update_user(row["id"], {"reset_verified": True})
        return True, ""
    repo.update_user(row["id"], {"reset_tries": int(row.get("reset_tries") or 0) + 1})
    if "Kalan deneme hakkı" in msg:
        left = int(msg.rsplit(":", 1)[1])
        return False, f"Kod hatalı. Kalan deneme hakkı: {left}"
    return False, msg


def complete_reset(repo, username: str, new_password: str) -> None:
    row = repo.user_by_username(username)
    if row is None or not row.get("reset_verified"):
        raise ValueError("Önce e-posta ile gelen kodu doğrulayın.")
    set_password(repo, row["id"], new_password)


def clear_password(repo, user_id) -> None:
    """Yönetici sıfırlaması: şifre silinir; kullanıcı bir sonraki girişte kendi şifresini belirler."""
    repo.update_user(user_id, {"password_hash": None, "failed_attempts": 0, "locked_until": None,
                               "reset_digest": None, "reset_expires": None, "reset_tries": 0,
                               "reset_verified": False})


EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def register(repo, username: str, email: str, password: str) -> None:
    """Önceden tanımlı bir hesabı ilk kez kaydeder: e-posta ve şifre. Kayıtlı hesap yeniden kaydedilemez."""
    row = repo.user_by_username(username)
    if row is None or not row.get("active", True):
        raise ValueError("Hesap bulunamadı.")
    if row.get("password_hash"):
        raise ValueError("Bu hesap zaten kayıtlı. Giriş yapın ya da şifrenizi sıfırlayın.")
    mail = (email or "").strip()
    if not EMAIL_RE.match(mail):
        raise ValueError("Geçerli bir e-posta adresi girin.")
    weak = check_password_strength(password)
    if weak:
        raise ValueError(weak)
    repo.update_user(row["id"], {"email": mail, "password_hash": hash_password(password),
                                 "failed_attempts": 0, "locked_until": None})


def delete_account(repo, actor_id, target_id) -> None:
    """Hesap silme: yalnızca yönetici yapabilir; kendini silemez."""
    actor = next((u for u in repo.users() if u["id"] == actor_id), None)
    if actor is None or not actor.get("is_admin"):
        raise ValueError("Hesap silme yalnızca proje yöneticisine açıktır.")
    if actor_id == target_id:
        raise ValueError("Kendi hesabınızı silemezsiniz.")
    if not any(u["id"] == target_id for u in repo.users()):
        raise ValueError("Hesap bulunamadı.")
    repo.delete_user(target_id)
