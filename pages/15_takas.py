"""Vardiya takası: iki atamayı, kuralları kontrol ederek değiştirir."""
from datetime import date, timedelta

import streamlit as st

from core.errors import AppError, log_error
from services.swap import apply_swap, preview_swap
from ui.common import fetch, flash, fmt_date, get_calendar, get_repo, guarded, load_ctx, show_flash

repo = get_repo()
cal = get_calendar()
show_flash()
st.title("Vardiya takası")
st.caption("Öneriden yapılmış iki atamayı takas edersiniz: aynı gündeyse iki kişi gemi değiştirir, farklı günlerdeyse "
           "kişiler vardiyalarını değiştirir. İki taraf da yeni vardiya için tüm kurallara (izin, vardiya çıkışı, "
           "haftalık sınır, aylık kapasite, veto, gemi geçmişi) uymalıdır. Sabit vardiya günleri bu ekrandan takas edilmez.")

ctx = load_ctx()
rows = fetch(repo.assignments)
today = date.today()
rng = st.date_input("Tarih aralığı", value=(today - timedelta(days=3), today + timedelta(days=30)),
                    format="DD.MM.YYYY")
if not (isinstance(rng, (tuple, list)) and len(rng) == 2):
    st.info("Takvimden başlangıç ve bitiş tarihini seçin.")
    st.stop()

shown = [r for r in rows if rng[0] <= date.fromisoformat(str(r["work_date"])[:10]) <= rng[1]
         and r["personnel_id"] in ctx.people and r["ship_id"] in ctx.ships]
if len(shown) < 2:
    st.info("Takas için aralıkta en az iki atama olmalı. Atamalar Öneri veya Çok günlü plan sayfasından yapılır.")
    st.stop()

label = {r["id"]: f'{fmt_date(date.fromisoformat(str(r["work_date"])[:10]))}: {ctx.people[r["personnel_id"]].name} '
                  f'→ {ctx.ships[r["ship_id"]].name}' for r in shown}
ids = [r["id"] for r in shown]
id1 = st.selectbox("1. vardiya", ids, format_func=label.get)
id2 = st.selectbox("2. vardiya", ids, index=1, format_func=label.get)

if id1 == id2:
    st.warning("İki farklı vardiya seçin.")
    st.stop()

with guarded():
    chk = preview_swap(repo, cal, id1, id2)
    if chk.ok:
        st.success("Takas kurallara uygun.")
    else:
        st.error("Takas yapılamaz:")
        for problem in chk.problems:
            st.write("- " + problem)
    if chk.ok and st.button("Takası uygula", type="primary"):
        try:
            apply_swap(repo, cal, id1, id2)
        except AppError as exc:
            log_error(exc.code, exc.detail)
            raise
        flash("Takas yapıldı. Geçmiş sayfasına kaydedildi.")
        st.rerun()
