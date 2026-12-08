"""Haftalık / aylık takvim: kim hangi gün nerede, renkli tablo."""
from datetime import date, timedelta

import streamlit as st

from core.constants import ROLES, WEEKDAYS
from core.grid import person_cells
from core.reporting import cell_label, ship_codes
from core.schedule import iter_days, month_bounds, week_bounds
from ui.common import fmt_date, load_ctx, show_flash
from ui.render import grid_html, legend_html

show_flash()
st.title("Takvim")

c1, c2 = st.columns(2)
view = c1.radio("Görünüm", ["Hafta", "Ay"], horizontal=True)
d = c2.date_input("Tarih (haftanın veya ayın herhangi bir günü)", value=date.today(), format="DD.MM.YYYY")
roles = st.multiselect("Roller", ROLES, default=list(ROLES))

ctx = load_ctx()
if view == "Hafta":
    start, end = week_bounds(d)
else:
    start, end = month_bounds(d.year, d.month)
days = list(iter_days(start, end))
st.caption(f"{fmt_date(start)} - {fmt_date(end)}")

codes = ship_codes(ctx)
people = sorted((p for p in ctx.people.values() if p.active and p.role in roles),
                key=lambda p: (ROLES.index(p.role), p.name))
if not people:
    st.info("Gösterilecek personel yok.")
    st.stop()

headers = []
for day in days:
    kind = ctx.calendar.day_type(day)
    if kind == "normal":
        kind = "weekend" if day.weekday() >= 5 else "normal"
    label = f"{day.day} {WEEKDAYS[day.weekday()][:3]}" if view == "Ay" else f"{day.day}.{day.month:02d} {WEEKDAYS[day.weekday()][:3]}"
    headers.append((label, kind))

rows = [(p.name, [(c.code, cell_label(c, ctx, codes, full=(view == "Hafta")))
                  for c in person_cells(p, days, ctx)]) for p in people]
st.markdown(grid_html(headers, rows), unsafe_allow_html=True)
legend = {codes[s.id]: s.name for s in ctx.ships.values()} if view == "Ay" else None
st.markdown(legend_html(legend), unsafe_allow_html=True)
st.caption("Başlıkta sarı arefe, kırmızımsı bayram/resmi tatil, gri hafta sonudur. Tablo yana kaydırılır.")
