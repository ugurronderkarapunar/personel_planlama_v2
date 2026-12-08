"""Aylık vardiya sayısı ve saat hesabı."""
from datetime import date

import pandas as pd
import streamlit as st

from core.constants import MONTHLY_NORMAL_CAPACITY
from core.hours import month_summary
from ui.common import DAY_TYPE_LABEL, get_calendar, guarded, load_ctx, show_flash

show_flash()
st.title("Saat hesabı")

ctx = load_ctx()
cal = get_calendar()
today = date.today()

c1, c2 = st.columns(2)
year = c1.selectbox("Yıl", list(range(today.year - 2, today.year + 3)), index=2)
months = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül",
          "Ekim", "Kasım", "Aralık"]
month = c2.selectbox("Ay", list(range(1, 13)), index=today.month - 1, format_func=lambda m: months[m - 1])
if not cal.covers_year(year):
    st.warning(f"holidays.json dosyasında {year} yılı için kayıt yok; bayram ve arefe saatleri hesaba katılmaz.")

people = sorted((p for p in ctx.people.values() if p.active), key=lambda p: p.name)
if not people:
    st.info("Hesaplanacak personel yok.")
    st.stop()

rows, summaries = [], {}
with guarded():
    for p in people:
        s = month_summary(p, year, month, ctx)
        summaries[p.id] = s
        rows.append({"Personel": p.name, "Rol": p.role, "Durum": p.status, "Vardiya sayısı": s["shift_count"],
                     "Normal saat": s["normal_hours"],
                     "Kalan kapasite": MONTHLY_NORMAL_CAPACITY - s["normal_hours"],
                     "Bayram/arefe saati": s["holiday_hours"],
                     "Toplam saat": s["normal_hours"] + s["holiday_hours"]})
if rows:
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    st.caption(f"Normal kapasite {MONTHLY_NORMAL_CAPACITY} saat. Bayram ve arefe saatleri bu kapasiteye sayılmaz, ayrı gösterilir.")

    pid = st.selectbox("Günlük döküm", [p.id for p in people], format_func=lambda i: ctx.people[i].name)
    days = summaries[pid]["days"]
    if days:
        st.dataframe(pd.DataFrame([{
            "Tarih": f"{r['date']:%d.%m.%Y}", "Gün tipi": DAY_TYPE_LABEL[r["day_type"]],
            "Vardiya": "Evet" if r["worked"] else "—", "Vardiya çıkışı": "Evet" if r["exit"] else "—",
            "Normal saat": r["normal"], "Bayram/arefe saati": r["holiday"]} for r in days]),
            use_container_width=True, hide_index=True)
    else:
        st.caption("Bu ayda kayıtlı vardiya yok.")
