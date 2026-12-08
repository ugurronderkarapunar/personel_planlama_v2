"""Çarkçı ve kaptan görüşleri: puan (1-5), veto, neden."""
import pandas as pd
import streamlit as st

from core.constants import ROLE_CAPTAIN, ROLE_ENGINEER, ROLE_OILER
from core.errors import ValidationError
from ui.common import fetch, flash, get_repo, guarded, show_flash

repo = get_repo()
show_flash()
st.title("Çarkçı ve kaptan görüşleri")

people, ships, opinions = fetch(repo.personnel, repo.ships, repo.opinions)
by_id = {p["id"]: p for p in people}
ship_name = {s["id"]: s for s in ships}

evaluators = [p for p in people if p["role"] in (ROLE_ENGINEER, ROLE_CAPTAIN)]
oilers = [p for p in people if p["role"] == ROLE_OILER]
if not evaluators or not oilers:
    st.info("Görüş girmek için en az bir çarkçı/kaptan ve bir yağcı kayıtlı olmalıdır.")
    st.stop()

ev_id = st.selectbox("Görüşü veren", [p["id"] for p in evaluators],
                     format_func=lambda i: f'{by_id[i]["full_name"]} ({by_id[i]["role"]}, '
                                           f'{ship_name[by_id[i]["ship_id"]]["name"] if by_id[i].get("ship_id") else "gemi yok"})')
ev = by_id[ev_id]
if not ev.get("ship_id"):
    st.warning("Bu kişinin mevcut gemisi seçilmemiş; görüşü hiçbir geminin önerisinde kullanılmaz.")
else:
    dm = ship_name[ev["ship_id"]].get("decision_maker")
    st.caption(f'{ship_name[ev["ship_id"]]["name"]} için karar verici: {dm or "belirtilmedi (her iki taraftan veto engeller)"}.')

oiler_id = st.selectbox("Yağcı", [p["id"] for p in oilers], format_func=lambda i: by_id[i]["full_name"])
existing = next((o for o in opinions if o["evaluator_id"] == ev_id and o["oiler_id"] == oiler_id), {})
k = f"op{ev_id}_{oiler_id}"

score = st.radio("Puan (5 en iyi, 1 en kötü)", [None, 1, 2, 3, 4, 5], horizontal=True, key=k + "s",
                 index=[None, 1, 2, 3, 4, 5].index(existing.get("score")),
                 format_func=lambda v: "Puan yok" if v is None else str(v))
veto = st.checkbox("İstemiyorum (veto)", value=existing.get("veto", False), key=k + "v",
                   help="Karar verici işaretlerse yağcı bu gemide önerilmez.")
reason = st.text_area("Neden", value=existing.get("reason", ""), key=k + "r")

if st.button("Görüşü kaydet", type="primary"):
    with guarded():
        if score is None and not veto:
            raise ValidationError("Puan seçin veya veto işaretleyin.")
        repo.save_opinion(ev_id, oiler_id, score, veto, reason)
        flash("Görüş kaydedildi.")
        st.rerun()

st.subheader(f"{ev['full_name']} tarafından girilen görüşler")
mine = [o for o in opinions if o["evaluator_id"] == ev_id]
if mine:
    st.dataframe(pd.DataFrame([{
        "Yağcı": by_id.get(o["oiler_id"], {}).get("full_name", "?"),
        "Puan": o["score"] if o["score"] is not None else "—",
        "Veto": "Evet" if o["veto"] else "—", "Neden": o["reason"]} for o in mine]),
        use_container_width=True, hide_index=True)
    oid = st.selectbox("Silinecek görüş", [o["id"] for o in mine],
                       format_func=lambda i: by_id.get(next(o["oiler_id"] for o in mine if o["id"] == i), {}).get("full_name", "?"))
    if st.button("Görüşü sil"):
        with guarded():
            repo.delete_opinion(oid)
            flash("Görüş silindi.")
            st.rerun()
else:
    st.caption("Bu kişi henüz görüş girmemiş.")
