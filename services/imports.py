"""Excel'den toplu personel yükleme: şablon üretme ve dosya okuma."""
from __future__ import annotations

import io

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

from core.errors import ValidationError
from core.importer import HEADERS, SHIP_HEADERS, ship_key
from core.validators import upper_tr


def template_xlsx() -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Personel"
    for c, h in enumerate(HEADERS, 1):
        cell = ws.cell(row=1, column=c, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="14607A")
        ws.column_dimensions[chr(64 + c)].width = 22
    ws.append(["AHMET YILMAZ", "Yağcı", "İzinci", "", "", "Pazar", "", "", "GEMİ A, GEMİ B", ""])
    ws.append(["MEHMET KAYA", "Çarkçı", "Sabit", "GEMİ A", "Pazartesi, Çarşamba, Cuma", "Pazar", "", "", "", ""])
    ws.append(["ALİ YAĞCI", "Yağcı", "Grupçu", "", "Pazartesi, Çarşamba, Cuma", "Pazar", "", "", "",
               "Pazartesi=GEMİ A; Çarşamba=GEMİ A; Cuma=GEMİ B"])
    info = wb.create_sheet("Açıklama")
    for line in [
        "Rol: Yağcı, Çarkçı veya Kaptan.",
        "Durum: Sabit, Grupçu, İzinci, Tersane 8-5, Tersane Nöbet (boş bırakılırsa Sabit).",
        "Grupçu: Gemi sütunu boş kalabilir; her vardiya gününün gemisini Gün-Gemi Planı'nda yazın.",
        "Gün-Gemi Planı: 'Pazartesi=GEMİ A; Cuma=GEMİ B' biçiminde, gemiler ';' ile ayrılır. Yalnızca Grupçu için kullanılır.",
        "Gemi: Sabit için zorunlu (gemi önce uygulamada kayıtlı olmalı). İzinci için isteğe bağlı.",
        "Vardiya günleri: yalnızca Sabit için, en fazla 3 gün ve ardışık olmayan (virgülle ayırın).",
        "Haftalık izin: tam 1 gün, vardiya günlerinden biri olamaz.",
        "Tersane günleri: Tersane 8-5 ve Tersane Nöbet için zorunlu. Nöbet gemisi: yalnızca Nöbet için.",
        "Geçmiş gemiler: yalnızca Yağcı için, virgülle ayırın.",
        "Gün adları: Pazartesi, Salı, ... veya Pzt, Sal, Çar, Per, Cum, Cmt, Paz.",
        "Örnek satırları silip kendi personelinizi yazın. Zaten kayıtlı isimler atlanır.",
    ]:
        info.append([line])
    info.column_dimensions["A"].width = 110
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def read_xlsx(data: bytes) -> list:
    """İlk sayfayı okur; başlıkları şablonla eşleştirir (büyük/küçük harf ve Türkçe karakter duyarsız)."""
    try:
        ws = load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets[0]
    except Exception as exc:  # noqa: BLE001
        raise ValidationError(f"Excel dosyası okunamadı: {exc}") from exc
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise ValidationError("Dosya boş.")
    known = {upper_tr(h): h for h in HEADERS}
    cols = {i: known[upper_tr(str(h))] for i, h in enumerate(rows[0]) if h and upper_tr(str(h)) in known}
    if "Ad Soyad" not in cols.values():
        raise ValidationError("'Ad Soyad' sütunu bulunamadı. İndirdiğiniz şablonu kullanın.")
    out = []
    for r in rows[1:]:
        rec = {cols[i]: ("" if r[i] is None else str(r[i]).strip()) for i in cols if i < len(r)}
        if any(rec.values()):
            out.append(rec)
    return out


def ship_template_xlsx() -> bytes:
    """Gemi toplu yükleme şablonu: Gemi Adı ve Makine Tipi."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Gemiler"
    for c, h in enumerate(SHIP_HEADERS, 1):
        cell = ws.cell(row=1, column=c, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="14607A")
        ws.column_dimensions[chr(64 + c)].width = 30
    ws.append(["GEMİ A", "MAKİNE 1, MAKİNE 2"])
    ws.append(["GEMİ B", "MAKİNE 1"])
    info = wb.create_sheet("Açıklama")
    for line in [
        "Gemi Adı: zorunlu. Aynı gemi için birden çok satır yazabilirsiniz.",
        "Makine Tipi: isteğe bağlı. Birden çok makine tipini virgülle ayırın (ör. MAKİNE 1, MAKİNE 2).",
        "Dosyada olup uygulamada olmayan makine tipleri otomatik oluşturulur.",
        "Aynı adlı gemi zaten varsa yeni gemi eklenmez; makine eşleştirmesi bu dosyadaki değerlerle güncellenir.",
        "Makine Tipi boş bırakılan mevcut gemilerin eşleştirmesine dokunulmaz.",
        "Örnek satırları silip kendi gemilerinizi yazın.",
    ]:
        info.append([line])
    info.column_dimensions["A"].width = 110
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def read_ship_xlsx(data: bytes) -> list:
    """İlk sayfadan gemi satırlarını okur (başlıklar büyük/küçük harf ve Türkçe karakter duyarsız)."""
    try:
        ws = load_workbook(io.BytesIO(data), read_only=True, data_only=True).worksheets[0]
    except Exception as exc:  # noqa: BLE001
        raise ValidationError(f"Excel dosyası okunamadı: {exc}") from exc
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        raise ValidationError("Dosya boş.")
    known = {ship_key(h): h for h in SHIP_HEADERS}
    cols = {i: known[ship_key(h)] for i, h in enumerate(rows[0]) if h and ship_key(h) in known}
    if "Gemi Adı" not in cols.values():
        raise ValidationError("'Gemi Adı' sütunu bulunamadı. İndirdiğiniz gemi şablonunu kullanın.")
    out = []
    for r in rows[1:]:
        rec = {cols[i]: ("" if r[i] is None else str(r[i]).strip()) for i in cols if i < len(r)}
        if any(rec.values()):
            out.append(rec)
    return out


def apply_ship_import(repo, items) -> dict:
    """Ayrıştırılmış gemileri veritabanına yazar. Mevcut gemiler tekrar eklenmez."""
    ships = {ship_key(s["name"]): s["id"] for s in repo.ships()}
    machines = {ship_key(m["name"]): m["id"] for m in repo.machine_types()}
    stats = {"gemi_eklendi": 0, "gemi_guncellendi": 0, "makine_eklendi": 0}
    for it in items:
        for m in it.machines:
            if ship_key(m) not in machines:
                machines[ship_key(m)] = repo.add_machine_type(m)["id"]
                stats["makine_eklendi"] += 1
        if ship_key(it.name) in ships:
            sid = ships[ship_key(it.name)]
            stats["gemi_guncellendi"] += 1
        else:
            sid = repo.add_ship(it.name, False, None)["id"]
            ships[ship_key(it.name)] = sid
            stats["gemi_eklendi"] += 1
        if it.machines:  # boş makine alanı mevcut eşleştirmeyi silmez
            repo.set_ship_machines(sid, [machines[ship_key(m)] for m in it.machines])
    return stats
