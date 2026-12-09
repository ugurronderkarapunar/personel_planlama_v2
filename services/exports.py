"""Excel ve PDF çıktıları. Türkçe karakterler için projeyle gelen DejaVu yazı tipi kullanılır."""
from __future__ import annotations

import io
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

FONT_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"

# hücre kodu -> dolgu rengi (ekrandaki renklerle uyumlu)
FILL = {"shift": "CFE3EC", "assigned": "BFE0C9", "watch": "CDE6E2", "yard": "DCD6EA",
        "leave": "F6D5C8", "exit": "EDE5C4", "off": "E6E6E6", "rest": "F4F4F4", "free": "FFFFFF"}
MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül",
          "Ekim", "Kasım", "Aralık"]


def _title(kind: str, year: int, month: int) -> str:
    return f"{kind} - {MONTHS[month - 1]} {year}"


# ---------------- Excel ----------------

def hours_xlsx(rows: list, year: int, month: int, capacity: int) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Aylık saat"
    ws["A1"] = _title("Aylık saat hesabı", year, month)
    ws["A1"].font = Font(bold=True, size=13)
    ws["A2"] = f"Normal kapasite {capacity} saat. Bayram/arefe saatleri kapasiteye sayılmaz."
    headers = list(rows[0].keys()) if rows else ["Personel"]
    for c, h in enumerate(headers, 1):
        cell = ws.cell(row=4, column=c, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="14607A")
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
    for r, row in enumerate(rows, 5):
        for c, h in enumerate(headers, 1):
            ws.cell(row=r, column=c, value=row[h])
        if row.get("Uyarı") == "Dolu":
            for c in range(1, len(headers) + 1):
                ws.cell(row=r, column=c).fill = PatternFill("solid", fgColor="F6D5C8")
        elif row.get("Uyarı") == "Yaklaşıyor":
            for c in range(1, len(headers) + 1):
                ws.cell(row=r, column=c).fill = PatternFill("solid", fgColor="F6E3B4")
    for c, h in enumerate(headers, 1):
        width = max([len(str(h))] + [len(str(r.get(h, ""))) for r in rows]) + 3
        ws.column_dimensions[get_column_letter(c)].width = min(max(width, 10), 30)
    ws.freeze_panes = "B5"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def schedule_xlsx(matrix: dict, year: int, month: int) -> bytes:
    wb = Workbook()
    ws = wb.active
    ws.title = "Vardiya çizelgesi"
    ws["A1"] = _title("Vardiya çizelgesi", year, month)
    ws["A1"].font = Font(bold=True, size=13)
    ws.cell(row=3, column=1, value="Personel").font = Font(bold=True)
    for i, d in enumerate(matrix["days"], 2):
        c = ws.cell(row=3, column=i, value=f"{d.day}\n{['Pt','Sa','Ça','Pe','Cu','Ct','Pz'][d.weekday()]}")
        c.alignment = Alignment(horizontal="center", wrap_text=True)
        c.font = Font(bold=True)
        ws.column_dimensions[get_column_letter(i)].width = 5
    ws.column_dimensions["A"].width = 26
    for r, (name, cells) in enumerate(matrix["rows"], 4):
        ws.cell(row=r, column=1, value=name)
        for i, (code, text) in enumerate(cells, 2):
            c = ws.cell(row=r, column=i, value=text)
            c.fill = PatternFill("solid", fgColor=FILL.get(code, "FFFFFF"))
            c.alignment = Alignment(horizontal="center")
    legend_row = len(matrix["rows"]) + 6
    ws.cell(row=legend_row, column=1, value="Gösterge").font = Font(bold=True)
    items = [f"{k} = {v}" for k, v in matrix["legend"].items()]
    items += ["İ = İzinli", "Ç = Vardiya çıkışı", "Hİ = Haftalık izin", "8-5 = Tersane 8-5", "N-Gx = Nöbet"]
    for i, t in enumerate(items, legend_row + 1):
        ws.cell(row=i, column=1, value=t)
    ws.freeze_panes = "B4"
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


# ---------------- PDF ----------------

def _pdf_fonts():
    """DejaVu yazı tipini kaydeder. Bulunamazsa Helvetica (Türkçe karakter eksik olabilir)."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    try:
        pdfmetrics.registerFont(TTFont("DejaVu", str(FONT_DIR / "DejaVuSans.ttf")))
        pdfmetrics.registerFont(TTFont("DejaVu-Bold", str(FONT_DIR / "DejaVuSans-Bold.ttf")))
        return "DejaVu", "DejaVu-Bold"
    except Exception:  # noqa: BLE001
        return "Helvetica", "Helvetica-Bold"


def _hex(h: str):
    from reportlab.lib import colors
    return colors.HexColor("#" + h)


def _build_pdf(story, title: str) -> bytes:
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.platypus import SimpleDocTemplate
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=24,
                      bottomMargin=24, title=title).build(story)
    return buf.getvalue()


def hours_pdf(rows: list, year: int, month: int, capacity: int, title: str = "Aylık saat hesabı",
              note: str = "") -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
    font, bold = _pdf_fonts()
    title = _title(title, year, month)
    story = [Paragraph(title, ParagraphStyle("t", fontName=bold, fontSize=14, leading=18)),
             Paragraph(note or f"Normal kapasite {capacity} saat. Bayram/arefe saatleri kapasiteye sayılmaz.",
                       ParagraphStyle("s", fontName=font, fontSize=8, leading=11)), Spacer(1, 8)]
    headers = list(rows[0].keys()) if rows else ["Personel"]
    data = [headers] + [[str(r[h]) for h in headers] for r in rows]
    style = [("FONTNAME", (0, 0), (-1, -1), font), ("FONTNAME", (0, 0), (-1, 0), bold),
             ("FONTSIZE", (0, 0), (-1, -1), 8), ("BACKGROUND", (0, 0), (-1, 0), _hex("14607A")),
             ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
             ("GRID", (0, 0), (-1, -1), 0.3, colors.grey), ("ALIGN", (3, 1), (-2, -1), "CENTER"),
             ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, _hex("F3F6F7")])]
    for i, r in enumerate(rows, 1):
        if r.get("Uyarı") == "Dolu":
            style.append(("BACKGROUND", (0, i), (-1, i), _hex("F6D5C8")))
        elif r.get("Uyarı") == "Yaklaşıyor":
            style.append(("BACKGROUND", (0, i), (-1, i), _hex("F6E3B4")))
    t = Table(data, repeatRows=1)
    t.setStyle(TableStyle(style))
    story.append(t)
    return _build_pdf(story, title)


def schedule_pdf(matrix: dict, year: int, month: int) -> bytes:
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, Spacer, Table, TableStyle
    font, bold = _pdf_fonts()
    title = _title("Vardiya çizelgesi", year, month)
    days = matrix["days"]
    header = ["Personel"] + [f"{d.day}" for d in days]
    data = [header] + [[name] + [t for _, t in cells] for name, cells in matrix["rows"]]
    style = [("FONTNAME", (0, 0), (-1, -1), font), ("FONTNAME", (0, 0), (-1, 0), bold),
             ("FONTSIZE", (0, 0), (-1, -1), 6), ("GRID", (0, 0), (-1, -1), 0.25, colors.grey),
             ("ALIGN", (1, 0), (-1, -1), "CENTER"), ("BACKGROUND", (0, 0), (-1, 0), _hex("E1E9ED"))]
    for r, (_, cells) in enumerate(matrix["rows"], 1):
        for c, (code, _) in enumerate(cells, 1):
            if code in FILL and code not in ("free",):
                style.append(("BACKGROUND", (c, r), (c, r), _hex(FILL[code])))
    t = Table(data, colWidths=[110] + [20] * len(days), repeatRows=1)
    t.setStyle(TableStyle(style))
    legend = "; ".join(f"{k} = {v}" for k, v in matrix["legend"].items())
    legend += ("; İ = İzinli; Ç = Vardiya çıkışı; Hİ = Haftalık izin; 8-5 = Tersane 8-5; N-Gx = Nöbet")
    story = [Paragraph(title, ParagraphStyle("t", fontName=bold, fontSize=14, leading=18)), Spacer(1, 6), t,
             Spacer(1, 8), Paragraph("Gösterge: " + legend, ParagraphStyle("l", fontName=font, fontSize=7, leading=10))]
    return _build_pdf(story, title)


def overtime_xlsx(rows: list, details: list, year: int, month: int, capacity: int) -> bytes:
    """Özet sayfası + bayram/arefe günlük dökümü (puantaj için)."""
    data = hours_xlsx(rows, year, month, capacity)
    wb = load_workbook(io.BytesIO(data))
    ws = wb.active
    ws.title = "Fazla mesai özeti"
    ws["A1"] = _title("Fazla mesai raporu", year, month)
    ws["A2"] = (f"Fazla mesai = {capacity} saati aşan normal saat + bayram/arefe saatleri.")
    d = wb.create_sheet("Bayram-arefe dökümü")
    heads = ["Personel", "Tarih", "Gün tipi", "Durum", "Saat"]
    for c, h in enumerate(heads, 1):
        cell = d.cell(row=1, column=c, value=h)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="14607A")
    for r in details:
        d.append([r[h] for h in heads])
    for col, w in zip("ABCDE", (26, 12, 22, 16, 8)):
        d.column_dimensions[col].width = w
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def overtime_pdf(rows: list, year: int, month: int, capacity: int) -> bytes:
    pdf_rows = [{k: v for k, v in r.items()} for r in rows]
    return hours_pdf(pdf_rows, year, month, capacity, title="Fazla mesai raporu",
                     note=f"Fazla mesai = {capacity} saati aşan normal saat + bayram/arefe saatleri.")
