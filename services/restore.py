"""Yedekten geri yükleme: JSON yedeğindeki EKSİK kayıtları veritabanına ekler.

Mevcut kayıtlara dokunmaz ve hiçbir şey silmez; bu yüzden iki kez çalıştırmak güvenlidir.
Tablo sırası üst tablolar (gemi, personel) önce gelecek şekilde seçilir ki yabancı anahtarlar tutsun.
"""
from __future__ import annotations

from db.repo import Repo


def restore_order() -> list:
    """Yedekteki tablo sırası: Repo.TABLES ile aynı (üst tablolar önce)."""
    return list(Repo.TABLES) + list(Repo.OPTIONAL_TABLES)


def plan_restore(current: dict, backup: dict, order) -> dict:
    """{tablo: (eklenecek_satırlar, atlanan_sayısı)}. Veritabanına yazmaz."""
    plan = {}
    for table in order:
        rows = backup.get(table) or []
        have = current.get(table) or []
        if rows and "id" in rows[0]:
            ids = {r.get("id") for r in have}
            new = [r for r in rows if r.get("id") not in ids]
        else:  # id'si olmayan tablolar (ör. ship_machines): tüm alanları aynı olan satır varsa atlanır
            new = [r for r in rows if not any(all(h.get(k) == v for k, v in r.items()) for h in have)]
        plan[table] = (new, len(rows) - len(new))
    return plan


def restore_backup(repo: Repo, backup: dict) -> dict:
    """Eksik kayıtları ekler. Dönüş: {tablo: (eklenen_sayısı, atlanan_sayısı)}."""
    order = restore_order()
    current = repo.export_all()          # güncel durum (önbellek temizlenir)
    plan = plan_restore(current, backup, order)
    report = {}
    for table in order:
        new, skipped = plan[table]
        if new:
            repo.restore_rows(table, new)
        report[table] = (len(new), skipped)
    return report
