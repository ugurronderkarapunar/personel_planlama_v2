"""Excel ve PDF raporları: aylık saat tablosu ve vardiya çizelgesi."""
from datetime import date

import streamlit as st

from core.reporting import hours_table, overtime_table, schedule_matrix
from services.exports import (hours_pdf, hours_xlsx, overtime_pdf, overtime_xlsx, schedule_pdf,
                              schedule_xlsx)
from ui.render import records
from ui.common import guarded, load_ctx, show_flash

show_flash()
st.title("Raporlar")

today = date.today()
MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül",
          "Ekim", "Kasım", "Aralık"]
c1, c2 = st.columns(2)
year = c1.selectbox("Yıl", list(range(today.year - 2, today.year + 3)), index=2)
month = c2.selectbox("Ay", list(range(1, 13)), index=today.month - 1, format_func=lambda m: MONTHS[m - 1])

ctx = load_ctx()
if not ctx.people:
    st.info("Rapor için önce personel ekleyin.")
    st.stop()
if not ctx.calendar.covers_year(year):
    st.warning(f"{year} yılı için bayram kaydı yok; bayram/arefe saatleri hesaba katılmaz (Ayarlar > Bayram takvimi).")

KINDS = {
    "saat_xlsx": ("Aylık saat (Excel)", "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "saat_pdf": ("Aylık saat (PDF)", "pdf", "application/pdf"),
    "plan_xlsx": ("Vardiya çizelgesi (Excel)", "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "plan_pdf": ("Vardiya çizelgesi (PDF)", "pdf", "application/pdf"),
    "mesai_xlsx": ("Fazla mesai / puantaj (Excel)", "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "mesai_pdf": ("Fazla mesai / puantaj (PDF)", "pdf", "application/pdf"),
}


def build(kind: str) -> bytes:
    if kind.startswith("mesai"):
        rows, details = overtime_table(ctx, year, month)
        if kind.endswith("xlsx"):
            return overtime_xlsx(rows, details, year, month, ctx.rules.monthly_capacity)
        return overtime_pdf(rows, year, month, ctx.rules.monthly_capacity)
    if kind.startswith("saat"):
        rows = hours_table(ctx, year, month)
        fn = hours_xlsx if kind.endswith("xlsx") else hours_pdf
        return fn(rows, year, month, ctx.rules.monthly_capacity)
    matrix = schedule_matrix(ctx, year, month)
    return (schedule_xlsx if kind.endswith("xlsx") else schedule_pdf)(matrix, year, month)


with st.expander("Fazla mesai önizleme"):
    ot_rows, _ = overtime_table(ctx, year, month)
    shown = [r for r in ot_rows if r["Fazla mesai toplamı"] > 0]
    if shown:
        st.caption(f"Fazla mesai = {ctx.rules.monthly_capacity} saati aşan normal saat + bayram/arefe saatleri.")
        records(shown, "Personel", key="ot")
    else:
        st.caption("Bu ay fazla mesai yok.")

st.caption("Önce raporu hazırlayın, ardından indirme düğmesi çıkar. Aylık saat raporunda 72 saat aşımı ve "
           "yaklaşanlar renkli işaretlenir.")
for key, (label, ext, mime) in KINDS.items():
    state_key = f"rep_{key}_{year}_{month}"
    c1, c2 = st.columns([2, 2])
    if c1.button(f"{label} hazırla", key="b" + state_key):
        with guarded():
            st.session_state[state_key] = build(key)
    if st.session_state.get(state_key):
        c2.download_button("İndir", st.session_state[state_key], key="d" + state_key,
                           file_name=f"{key}_{year}_{month:02d}.{ext}", mime=mime)
