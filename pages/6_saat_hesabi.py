"""Aylık vardiya sayısı ve saat hesabı, uyarılarla."""
from datetime import date

import streamlit as st

from core.alerts import build_alerts
from core.hours import month_summary
from core.reporting import hours_table
from ui.common import DAY_TYPE_LABEL, guarded, load_ctx, show_flash
from ui.render import records

show_flash()
st.title("Saat hesabı")

ctx = load_ctx()
today = date.today()
MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül",
          "Ekim", "Kasım", "Aralık"]
c1, c2 = st.columns(2)
year = c1.selectbox("Yıl", list(range(today.year - 2, today.year + 3)), index=2)
month = c2.selectbox("Ay", list(range(1, 13)), index=today.month - 1, format_func=lambda m: MONTHS[m - 1])
if not ctx.calendar.covers_year(year):
    st.warning(f"{year} yılı için bayram kaydı yok; bayram ve arefe saatleri hesaba katılmaz "
               "(Ayarlar > Bayram takvimi).")

people = sorted((p for p in ctx.people.values() if p.active), key=lambda p: p.name)
if not people:
    st.info("Hesaplanacak personel yok.")
    st.stop()

with guarded():
    rows = hours_table(ctx, year, month)
    alerts = build_alerts(ctx, date(year, month, min(today.day, 28)) if (year, month) != (today.year, today.month) else today)
    if alerts:
        with st.expander(f"Uyarılar ({len(alerts)})", expanded=True):
            for a in alerts:
                (st.error if a.level == "kritik" else st.warning)(f"**{a.name}**: {a.text}")
    records(rows, "Personel", key="hours")
    st.caption(f"Normal kapasite {ctx.rules.monthly_capacity} saat, uyarı eşiği {ctx.rules.warn_hours} saat. "
               "Bayram ve arefe saatleri kapasiteye sayılmaz, ayrı gösterilir.")

    pid = st.selectbox("Günlük döküm", [p.id for p in people], format_func=lambda i: ctx.people[i].name)
    days = month_summary(ctx.people[pid], year, month, ctx)["days"]
    if days:
        records([{"Tarih": f"{r['date']:%d.%m.%Y}", "Gün tipi": DAY_TYPE_LABEL[r["day_type"]],
                  "Vardiya": "Evet" if r["worked"] else "—", "Vardiya çıkışı": "Evet" if r["exit"] else "—",
                  "Normal saat": r["normal"], "Bayram/arefe saati": r["holiday"]} for r in days],
                "Tarih", key="hours_day")
    else:
        st.caption("Bu ayda kayıtlı vardiya yok.")
