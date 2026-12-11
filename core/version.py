"""Uygulama sürümü. Her yayında burası ve CHANGELOG.md birlikte güncellenir (bir test bunu denetler)."""

APP_VERSION = "3.2.0"
RELEASE_DATE = "2026-12-11"


def current_release_notes() -> str:
    """CHANGELOG.md içinde yalnızca bu sürümün bölümünü döndürür (bulunamazsa boş)."""
    from pathlib import Path
    path = Path(__file__).resolve().parent.parent / "CHANGELOG.md"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    out, on = [], False
    for line in lines:
        if line.startswith("## "):
            if on:
                break
            on = line.startswith(f"## {APP_VERSION}")
            continue
        if on:
            out.append(line)
    return "\n".join(out).strip()
