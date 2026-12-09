"""Günlük toplu görünüm: seçilen günde tüm gemilerin durumu tek ekranda."""
from datetime import date

import streamlit as st

from core.overview import day_overview, whatsapp_text
from ui.common import day_badge, fmt_date, get_calendar, load_ctx, show_flash

show_flash()
st.title("Günlük durum")

d = st.date_input("Gün", value=date.today(), key="ov_date", format="DD.MM.YYYY")
ctx = load_ctx()
cal = ctx.calendar
ov = day_overview(d, ctx)
st.markdown(f"**{fmt_date(d)}** &nbsp; {day_badge(cal.day_type(d))}", unsafe_allow_html=True)

m = st.columns(4)
m[0].metric("Eksik", ov.total_missing)
m[1].metric("İzinli", len(ov.on_leave))
m[2].metric("Atanan", sum(len(s.assigned) for s in ov.ships))
m[3].metric("Vardiya çıkışı", len(ov.exits))

if ov.total_missing:
    st.warning(f"{ov.total_missing} kişilik eksik var. Öneri sayfasından aday bulabilirsiniz.")
if not ctx.ships:
    st.info("Henüz gemi yok. Gemi ve makine sayfasından ekleyin.")

for sd in ov.ships:
    with st.container(border=True):
        st.markdown(f"**{sd.ship.name}**" + (" (tersanede)" if sd.ship.in_shipyard else ""))
        if sd.required:
            st.caption(f"Yağcı: {sd.oilers_present} / {sd.required} gerekli")
        if sd.working:
            st.caption("Çalışanlar: " + ", ".join(f"{p.name} ({kind})" for p, kind in sd.working))
        if sd.absent:
            st.caption("İzinli (vardiyası vardı): " + ", ".join(p.name for p in sd.absent))
        if sd.assigned:
            st.caption("Atananlar: " + ", ".join(p.name for p in sd.assigned))
        if sd.missing:
            st.error(f"Eksik: {sd.missing} kişi")
        elif sd.absent:
            st.success("Eksik yok: izinli kişilerin yerine atama yapılmış.")
        elif not (sd.working or sd.assigned):
            st.caption("Bu gün bu gemide vardiya yok.")

with st.expander(f"Vardiya çıkışındakiler ({len(ov.exits)})"):
    for p, ship in ov.exits:
        st.write(f"{p.name} (dün {ship} gemisinde vardiya yaptı)")
    if not ov.exits:
        st.caption("Kimse yok.")
with st.expander(f"Tersane 8-5 ({len(ov.yard_day)})"):
    st.write(", ".join(p.name for p in ov.yard_day) or "Kimse yok.")
with st.expander(f"Bugün izinde olanlar ({len(ov.on_leave)})"):
    st.write(", ".join(p.name for p in ov.on_leave) or "Kimse yok.")
with st.expander("Mesaj olarak kopyala"):
    st.code(whatsapp_text(ov), language=None)
