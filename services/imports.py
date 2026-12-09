"""Excel'den toplu personel yükleme: şablon üretme ve dosya okuma."""
from __future__ import annotations

import io

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill

from core.errors import ValidationError
from core.importer import HEADERS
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
    ws.append(["AHMET YILMAZ", "Yağcı", "İzinci", "", "", "Pazar", "", "", "GEMİ A, GEMİ B"])
    ws.append(["MEHMET KAYA", "Çarkçı", "Sabit", "GEMİ A", "Pazartesi, Çarşamba, Cuma", "Pazar", "", "", ""])
    info = wb.create_sheet("Açıklama")
    for line in [
        "Rol: Yağcı, Çarkçı veya Kaptan.",
        "Durum: Sabit, İzinci, Tersane 8-5, Tersane Nöbet (boş bırakılırsa Sabit).",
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
