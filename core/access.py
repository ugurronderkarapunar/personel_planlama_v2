"""Rol bazlı yetki kuralları (saf fonksiyonlar; veritabanı yok).

Her kullanıcının iki listesi vardır:
- manages: yönettiği roller (bu rollerde ekleme, değiştirme, planlama yetkisi)
- views:   görebildiği roller (yalnızca okuma). Yönetilen roller görülenlerin içinde olmalıdır.
Proje yöneticisi (is_admin) her rolü görür ve yönetir.
"""
from dataclasses import dataclass

from .constants import ROLE_CAPTAIN, ROLE_ENGINEER, ROLE_OILER

# Henüz personel rolü olarak tanımlı olmayan roller de yetki tanımında kullanılabilir (bölüm eklenince).
KNOWN_ROLES = (ROLE_OILER, ROLE_ENGINEER, ROLE_CAPTAIN, "Güverte Lt.", "Gemici")


@dataclass(frozen=True)
class User:
    id: int
    username: str
    display_name: str
    manages: tuple = ()
    views: tuple = ()
    is_admin: bool = False
    active: bool = True


def validate_scopes(manages, views) -> list:
    """Yetki tanımındaki hataların listesi (boşsa geçerli)."""
    errors = []
    unknown = (set(manages) | set(views)) - set(KNOWN_ROLES)
    if unknown:
        errors.append(f"Bilinmeyen rol: {', '.join(sorted(unknown))}.")
    if not set(manages) <= set(views):
        errors.append("Yönetilen roller görülebilir roller içinde olmalı.")
    return errors


def can_view(user: User, role: str) -> bool:
    return user.is_admin or role in user.views


def can_manage(user: User, role: str) -> bool:
    return user.is_admin or role in user.manages


def visible_people(user: User, people) -> list:
    return [p for p in people if can_view(user, p.role)]


def user_from_row(row: dict) -> User:
    return User(id=row["id"], username=row["username"], display_name=row.get("display_name") or row["username"],
                manages=tuple(row.get("manages") or []), views=tuple(row.get("views") or []),
                is_admin=bool(row.get("is_admin")), active=bool(row.get("active", True)))


# Yalnızca proje yöneticisinin açabildiği sayfalar (sayfa dosyasının adı, uzantısız).
ADMIN_ONLY_PAGES = frozenset({"2_personel", "1_gemi_makine", "12_gecmis", "7_yedek_hatalar"})


def can_open_page(user: User, page: str) -> bool:
    return user.is_admin or page not in ADMIN_ONLY_PAGES


def admin_only_pages_hidden(user: User) -> set:
    """Bu kullanıcıdan gizlenecek sayfalar."""
    return set() if user.is_admin else set(ADMIN_ONLY_PAGES)
