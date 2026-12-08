"""Özet: bugünün durumu ve temel sayılar."""
from datetime import date

import streamlit as st

from core.constants import ROLES
from ui.common import day_badge, fmt_date, get_calendar, guarded, load_ctx, show_flash

show_flash()
st.title("Personel Planlama")

ctx = load_ctx()
cal = get_calendar()
today = date.today()

st.markdown(f"**{fmt_date(today)}** &nbsp; {day_badge(cal.day_type(today))}", unsafe_allow_html=True)
if not cal.covers_year(today.year):
    st.warning(f"config/holidays.json dosyasında {today.year} yılı için bayram kaydı yok. "
               "Saat hesabı bayramları normal gün sayar; dosyayı güncelleyin.")

cols = st.columns(2 + len(ROLES))
cols[0].metric("Gemi", len(ctx.ships))
cols[1].metric("Personel", len(ctx.people))
for col, role in zip(cols[2:], ROLES):
    col.metric(role, sum(1 for p in ctx.people.values() if p.role == role))

st.subheader("Bugünkü atamalar")
todays = [a for a in ctx.assignments if a.work_date == today]
if not todays:
    st.caption("Bugün için öneriden yapılmış atama yok. Atama yapmak için Öneri sayfasını açın.")
for a in todays:
    st.write(f"**{ctx.people[a.person_id].name}** → {ctx.ships[a.ship_id].name}")

if not ctx.ships:
    st.info("Başlamak için Gemi ve makine sayfasından gemi ekleyin, ardından personeli girin.")
