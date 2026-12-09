"""Öneri sayfası: gün ve gemi için en uygun en fazla 4 yağcıyı önerir, seçileni atar."""
from datetime import date, timedelta

import streamlit as st

from core.constants import SUGGESTION_LIMIT
from core.errors import log_error
from core.schedule import is_on_leave
from core.suggest import suggest
from services.assign import assign_person, log_choice
from ui.common import (day_badge, fetch, flash, fmt_date, get_calendar, get_repo, guarded,
                       load_ctx, show_flash)

repo = get_repo()
cal = get_calendar()
show_flash()
st.title("Öneri")

d = st.date_input("Gün", value=date.today(), key="sugg_date", format="DD.MM.YYYY")
st.markdown(f"**{fmt_date(d)}** &nbsp; {day_badge(cal.day_type(d))}", unsafe_allow_html=True)
if not cal.covers_year(d.year):
    st.warning(f"holidays.json dosyasında {d.year} yılı yok; bayram/arefe saatleri hesaplanamaz.")

ctx = load_ctx()
assign_rows = fetch(repo.assignments)
if not ctx.ships:
    st.info("Önce Gemi ve makine sayfasından gemi ekleyin.")
    st.stop()

logged = st.session_state.setdefault("_logged_empty", set())
fair = st.checkbox("Adil dağılım: bu ay saati az olanı öne çıkar", value=bool(ctx.rules.fair_distribution),
                   help="Kapalıyken en yüksek puanlı önce gelir. Açıkken bu ayki normal saati az olan önce gelir "
                        f"(puanı {ctx.rules.fair_min_score} altındakiler sona atılır). Varsayılanı Ayarlar'dan değişir.")

for ship in sorted(ctx.ships.values(), key=lambda s: s.name):
    crew = [p for p in ctx.people.values() if p.ship_id == ship.id]
    today_rows = [a for a in assign_rows if a["ship_id"] == ship.id and str(a["work_date"])[:10] == d.isoformat()]
    title = ship.name + (" (tersanede)" if ship.in_shipyard else "")
    if today_rows:
        title += f" — {len(today_rows)} atama"
    with st.expander(title, expanded=bool(today_rows)):
        key = f"{ship.id}_{d.isoformat()}"
        crew_ids = [p.id for p in crew]
        name_of = lambda i: ctx.people[i].name

        has_leave = st.radio("İzin alan var mı?", ["Hayır", "Evet"], horizontal=True, key="hl" + key)
        on_leave = []
        if has_leave == "Evet":
            default = [p.id for p in crew if is_on_leave(p.id, d, ctx)]
            on_leave = st.multiselect("İzinli kişiler", crew_ids, default=default, key="ol" + key,
                                      format_func=name_of)
            if not crew_ids:
                st.caption("Bu gemiye kayıtlı personel yok. Personel sayfasında mevcut gemiyi seçin.")
        left = st.multiselect("Gemiden ayrılan (anlık değişiklik)", crew_ids, key="lf" + key,
                              format_func=name_of)
        out_ids = set(on_leave) | set(left)
        if out_ids:
            st.caption(f"Yerine {len(out_ids)} kişi gerekiyor.")
        else:
            st.caption("İzin alan yok: tüm personel üzerinden öneri hesaplanır.")

        for row in today_rows:
            c1, c2 = st.columns([4, 1])
            who = ctx.people[row["personnel_id"]].name if row["personnel_id"] in ctx.people else "(silinmiş kişi)"
            c1.write(f"**{who}** bu gemiye eklendi. Vardiya çıkışı: {fmt_date(d + timedelta(days=1))}")
            if c2.button("Geri al", key=f"undo{row['id']}"):
                with guarded():
                    repo.delete_assignment(row["id"])
                    flash(f"{who} ataması geri alındı.")
                    st.rerun()

        flag = "sg" + key
        if st.button("Aday öner", key="btn" + key, type="primary"):
            st.session_state[flag] = True
            logged.discard(key)
        if not st.session_state.get(flag):
            continue

        replaced = None
        if out_ids:
            replaced = st.selectbox("Kimin yerine?", [None] + sorted(out_ids), key="rp" + key,
                                    format_func=lambda i: "Belirtme" if i is None else name_of(i))

        with guarded():
            result = suggest(ship.id, d, ctx, exclude_ids=out_ids, fair=fair)
            if result.empty:
                st.warning("Bu gün için uygun aday yok.")
                if key not in logged:
                    log_error("ERR-PLN-006", f"gemi={ship.name} gün={d.isoformat()}")
                    logged.add(key)
            else:
                st.caption(f"En uygun {min(len(result.candidates), SUGGESTION_LIMIT)} aday")
            pick_reason = ""
            if len(result.candidates) > 1:
                pick_reason = st.text_input("Seçim nedeni (isteğe bağlı; ilk öneriden farklı seçerseniz Sapma raporuna yazılır)",
                                            key="rs" + key)
            for idx, c in enumerate(result.candidates):
                with st.container(border=True):
                    left_col, right_col = st.columns([4, 1])
                    left_col.markdown(f"**{c.name}**")
                    left_col.caption(f"{c.explain()}. Seçilirse vardiya çıkışı: {fmt_date(d + timedelta(days=1))}")
                    for w in c.warnings:
                        left_col.caption(w)
                    if right_col.button("Seç", key=f"pick{key}_{c.person_id}", use_container_width=True):
                        exit_day = assign_person(repo, cal, c.person_id, ship.id, d, replaced)
                        log_choice(repo, ship, d, result.candidates, idx, pick_reason)
                        flash(f"{c.name}, {ship.name} gemisine eklendi. Vardiya çıkışı: {fmt_date(exit_day)}")
                        st.rerun()
            if result.rejected:
                with st.popover("Elenenler ve nedenleri"):
                    for ev in result.rejected:
                        st.markdown(f"**{ev.person.name}**: " + "; ".join(r.text for r in ev.reasons))
