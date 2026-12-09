"""Rapor verisi: aylık saat tablosu ve vardiya çizelgesi (ekran, Excel ve PDF için ortak)."""
from __future__ import annotations

from datetime import date

from .constants import ROLE_OILER
from .grid import person_cells
from .hours import month_summary
from .models import Context
from .schedule import iter_days, month_bounds


def hours_table(ctx: Context, year: int, month: int) -> list:
    r = ctx.rules
    rows = []
    for p in sorted((p for p in ctx.people.values() if p.active), key=lambda p: p.name):
        s = month_summary(p, year, month, ctx)
        if s["normal_hours"] >= r.monthly_capacity:
            state = "Dolu"
        elif s["normal_hours"] >= r.warn_hours:
            state = "Yaklaşıyor"
        else:
            state = ""
        rows.append({
            "Personel": p.name, "Rol": p.role, "Durum": p.status,
            "Vardiya sayısı": s["shift_count"], "Normal saat": s["normal_hours"],
            "Kalan kapasite": r.monthly_capacity - s["normal_hours"],
            "Bayram/arefe saati": s["holiday_hours"],
            "Toplam saat": s["normal_hours"] + s["holiday_hours"], "Uyarı": state})
    return rows


def ship_codes(ctx: Context) -> dict:
    """Gemi -> kısa kod (G1, G2, ...) alfabetik. Rapor göstergesi için."""
    return {s.id: f"G{i}" for i, s in enumerate(sorted(ctx.ships.values(), key=lambda s: s.name), 1)}


SHORT = {"leave": "İ", "exit": "Ç", "off": "Hİ", "yard": "8-5", "rest": "", "free": ""}
FULL = {"leave": "İzinli", "exit": "Çıkış", "off": "H. izin", "yard": "8-5", "rest": "", "free": ""}


def cell_label(cell, ctx: Context, codes: dict, full: bool = False) -> str:
    """Hücrenin gösterilecek metni. full=True gemi adının tamamını, False kısa kodu (G1) yazar."""
    ship = ctx.ships.get(cell.ship_id)
    name = (ship.name if ship else "?") if full else codes.get(cell.ship_id, "G?")
    if cell.code in ("shift", "assigned"):
        return name
    if cell.code == "watch":
        return ("Nöbet " if full else "N-") + name
    return (FULL if full else SHORT).get(cell.code, "")


def schedule_matrix(ctx: Context, year: int, month: int) -> dict:
    """{'days': [date], 'rows': [(isim, [(kod, kısa_metin)])], 'legend': {...}}"""
    first, last = month_bounds(year, month)
    days = list(iter_days(first, last))
    codes = ship_codes(ctx)
    rows = []
    for p in sorted((p for p in ctx.people.values() if p.active), key=lambda p: (p.role != ROLE_OILER, p.name)):
        cells = [(c.code, cell_label(c, ctx, codes)) for c in person_cells(p, days, ctx)]
        rows.append((p.name, cells))
    legend = {codes[s.id]: s.name for s in ctx.ships.values()}
    return {"days": days, "rows": rows, "legend": legend}


def overtime_table(ctx: Context, year: int, month: int) -> tuple:
    """Puantaj için fazla mesai: kapasite üstü normal saat + bayram/arefe saatleri.

    Döner: (özet satırları, bayram/arefe günlük döküm satırları).
    """
    cap = ctx.rules.monthly_capacity
    rows, details = [], []
    for p in sorted((p for p in ctx.people.values() if p.active), key=lambda p: p.name):
        s = month_summary(p, year, month, ctx)
        over = max(0, s["normal_hours"] - cap)
        total = over + s["holiday_hours"]
        rows.append({"Personel": p.name, "Rol": p.role, "Normal saat": s["normal_hours"],
                     "Kapasite": cap, "Kapasite üstü saat": over,
                     "Bayram/arefe saati": s["holiday_hours"], "Fazla mesai toplamı": total})
        for r in s["days"]:
            if r["holiday"]:
                kind = "Arefe" if r["day_type"] == "arefe" else "Bayram / resmi tatil"
                what = "Vardiya çıkışı" if r["exit"] and not r["worked"] else "Çalıştı"
                details.append({"Personel": p.name, "Tarih": f"{r['date']:%d.%m.%Y}", "Gün tipi": kind,
                                "Durum": what, "Saat": r["holiday"]})
    rows.sort(key=lambda r: (-r["Fazla mesai toplamı"], r["Personel"]))
    return rows, details
