"""İzin kayıtları."""
from datetime import date, timedelta

import pandas as pd
import streamlit as st

from core.constants import LEAVE_TYPES
from core.errors import ValidationError
from core.schedule import iter_days
from core.validators import leave_day_count, validate_leave
from ui.common import fetch, flash, fmt_date, get_calendar, get_repo, guarded, show_flash

repo = get_repo()
cal = get_calendar()
show_flash()
st.title("İzinler")

people, leaves = fetch(repo.personnel, repo.leaves)
by_id = {p["id"]: p for p in people}

if not people:
    st.info("İzin girmek için önce personel ekleyin.")
    st.stop()

st.subheader("İzin ekle")
pid = st.selectbox("Personel", [p["id"] for p in people],
                   format_func=lambda i: f'{by_id[i]["full_name"]} ({by_id[i]["role"]})')
ltype = st.selectbox("İzin türü", LEAVE_TYPES)
rng = st.date_input("İzin tarihleri (başlangıç ve bitiş)", value=(date.today(), date.today()), format="DD.MM.YYYY")

if isinstance(rng, (tuple, list)) and len(rng) == 2:
    start, end = rng
    st.caption(f"İzin süresi: **{leave_day_count(start, end)} gün** (hafta sonu ve bayramlar dahil)")
    special = [d for d in iter_days(start, end) if cal.day_type(d) != "normal"]
    if special:
        st.caption(f"Bu aralıkta {len(special)} bayram/arefe günü var.")
    back = st.date_input("İş başı tarihi", value=end + timedelta(days=1), key=f"back_{start}_{end}",
                         format="DD.MM.YYYY")
    if st.button("İzni kaydet", type="primary"):
        with guarded():
            validate_leave(start, end, back)
            repo.add_leave(pid, ltype, start, end, back)
            flash("İzin kaydedildi.")
            st.rerun()
else:
    st.info("Takvimden hem başlangıç hem bitiş tarihini seçin.")

st.subheader("Kayıtlı izinler")
if leaves:
    st.dataframe(pd.DataFrame([{
        "Personel": by_id.get(l["personnel_id"], {}).get("full_name", "?"), "Tür": l["leave_type"],
        "Başlangıç": l["start_date"], "Bitiş": l["end_date"], "İş başı": l["return_date"],
        "Gün": l["day_count"]} for l in leaves]), use_container_width=True, hide_index=True)
    lid = st.selectbox("Silinecek izin", [l["id"] for l in leaves],
                       format_func=lambda i: next(
                           f'{by_id.get(l["personnel_id"], {}).get("full_name", "?")} {l["start_date"]} - {l["end_date"]}'
                           for l in leaves if l["id"] == i))
    ok = st.checkbox("Silmeyi onaylıyorum")
    if st.button("İzni sil", disabled=not ok):
        with guarded():
            repo.delete_leave(lid)
            flash("İzin silindi.")
            st.rerun()
else:
    st.caption("Henüz izin kaydı yok.")
