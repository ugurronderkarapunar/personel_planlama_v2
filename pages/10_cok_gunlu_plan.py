"""Çok günlü öneri: bir gemi için birkaç günü kurallara uyarak birden planlar."""
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from core.constants import ROLE_OILER
from core.errors import AppError, log_error
from core.multiday import plan_days
from core.schedule import iter_days
from services.assign import assign_person
from ui.common import (DAY_TYPE_LABEL, flash, fmt_date, get_calendar, get_repo, guarded, load_ctx,
                       show_flash)

repo = get_repo()
cal = get_calendar()
show_flash()
st.title("Çok günlü plan")
st.caption("Seçilen günler sırayla hesaplanır. Önceki günlerin seçimi sonraki günlere yansır "
           "(vardiya çıkışı, haftalık sınır, aylık kapasite). Kaydedene kadar hiçbir şey değişmez.")

ctx = load_ctx()
if not ctx.ships:
    st.info("Önce gemi ekleyin.")
    st.stop()

ship_id = st.selectbox("Gemi", sorted(ctx.ships), format_func=lambda i: ctx.ships[i].name)
today = date.today()
rng = st.date_input("Tarih aralığı", value=(today, today + timedelta(days=6)), format="DD.MM.YYYY")
need = st.number_input("Her gün kaç kişi gerekli?", min_value=1, max_value=4, value=1)
oilers = [p for p in ctx.people.values() if p.role == ROLE_OILER and p.active]
exclude = st.multiselect("Bu planda kullanılmasın", [p.id for p in oilers],
                         format_func=lambda i: ctx.people[i].name)

if st.button("Planı hazırla", type="primary"):
    if not (isinstance(rng, (tuple, list)) and len(rng) == 2):
        st.warning("Takvimden başlangıç ve bitiş tarihini seçin.")
    elif (rng[1] - rng[0]).days > 30:
        st.warning("En fazla 31 günlük plan yapılabilir.")
    else:
        with guarded():
            plans = plan_days(ship_id, list(iter_days(rng[0], rng[1])), ctx, need=int(need),
                              exclude_ids=set(exclude))
            st.session_state["mdp"] = {"ship": ship_id, "plans": plans}
            short = [p for p in plans if p.shortfall]
            if short:
                log_error("ERR-PLN-006", f"çok günlü plan gemi={ctx.ships[ship_id].name} "
                                         f"eksik gün={[p.day.isoformat() for p in short]}")

state = st.session_state.get("mdp")
if state and state["ship"] == ship_id:
    plans = state["plans"]
    rows = []
    for p in plans:
        label = DAY_TYPE_LABEL[cal.day_type(p.day)]
        for i, c in enumerate(p.picks, 1):
            rows.append({"Gün": fmt_date(p.day), "Gün tipi": label, "Sıra": i, "Önerilen": c.name,
                         "Not": c.explain()})
        if p.shortfall:
            rows.append({"Gün": fmt_date(p.day), "Gün tipi": label, "Sıra": "—",
                         "Önerilen": f"{p.shortfall} kişi için aday yok", "Not": ""})
    st.subheader("Önerilen plan")
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    total = sum(len(p.picks) for p in plans)
    missing = sum(p.shortfall for p in plans)
    st.caption(f"{total} atama önerildi" + (f", {missing} kişilik eksik kaldı." if missing else "."))

    if total and st.button("Planı kaydet", type="primary"):
        ok, failed = 0, []
        for p in plans:
            for c in p.picks:
                try:
                    assign_person(repo, cal, c.person_id, ship_id, p.day)
                    ok += 1
                except AppError as exc:
                    log_error(exc.code, exc.detail)
                    failed.append(f"{fmt_date(p.day)} {c.name}: {exc.detail}")
        st.session_state.pop("mdp", None)
        flash(f"{ok} atama kaydedildi." + (f" {len(failed)} atama kurallara uymadığı için kaydedilemedi: "
                                            + "; ".join(failed) if failed else ""))
        st.rerun()

# ---------------- Haftalık taslak ----------------
st.divider()
st.subheader("Haftalık taslak")
st.caption("Seçilen tarih aralığındaki eksik gün-gemi boşluklarını sırayla önerir. "
           "'Taslağı kaydet' basılana kadar hiçbir şey değişmez; her atama kurallara göre tekrar kontrol edilir.")
rng = st.date_input("Tarih aralığı (başlangıç ve bitiş)", value=(date.today(), date.today() + timedelta(days=6)),
                    format="DD.MM.YYYY", key="draft_rng")
if isinstance(rng, (tuple, list)) and len(rng) == 2:
    if st.button("Taslak oluştur", key="draft_go"):
        from core.week_draft import draft_period
        with guarded():
            st.session_state["draft"] = draft_period(load_ctx(), rng[0], rng[1])
    res = st.session_state.get("draft")
    if res is not None:
        if res.items:
            st.dataframe(pd.DataFrame([{"Tarih": fmt_date(i.day), "Gemi": i.ship_name, "Kişi": i.person_name,
                                        "Tür": "Yedek" if i.is_relief else "Normal"} for i in res.items]),
                         hide_index=True)
        else:
            st.info("Bu aralıkta doldurulacak boşluk yok.")
        if res.unfilled:
            st.warning("Aday bulunamayan boşluklar: " + ", ".join(f"{fmt_date(d)} {n}" for d, n in res.unfilled))
        if res.items and st.button(f"Taslağı kaydet ({len(res.items)} atama)", type="primary", key="draft_save"):
            ok, failed = 0, []
            for i in res.items:
                try:
                    assign_person(repo, cal, i.person_id, i.ship_id, i.day)
                    ok += 1
                except AppError as exc:
                    log_error(exc.code, exc.detail)
                    failed.append(f"{fmt_date(i.day)} {i.person_name}: {exc.detail}")
            st.session_state.pop("draft", None)
            flash(f"{ok} atama kaydedildi." + (f" {len(failed)} atama kurallara uymadığı için kaydedilemedi: "
                                              + "; ".join(failed) if failed else ""))
            st.rerun()
