"""Personel ekleme, düzeltme ve silme."""
import pandas as pd
import streamlit as st

from core.constants import (ROLE_OILER, ROLES, STATUS_FIXED, STATUS_RELIEF, STATUS_YARD_DAY,
                            STATUS_YARD_WATCH, STATUSES, WEEKDAYS)
from core.errors import ValidationError
from core.validators import validate_name, validate_shift_days, validate_weekly_off, validate_yard_days
from ui.common import fetch, flash, get_repo, guarded, show_flash, weekday_label

repo = get_repo()
show_flash()
st.title("Personel")

people, ships, machine_links, history_rows = fetch(
    repo.personnel, repo.ships, repo.ship_machines, repo.history)

ship_name = {s["id"]: s["name"] for s in ships}
ship_ids = [None] + [s["id"] for s in ships]

# ---------------- Seçim ----------------
sel = st.selectbox("Personel", [None] + [p["id"] for p in people],
                   format_func=lambda i: "Yeni personel ekle" if i is None
                   else next(p["full_name"] + " (" + p["role"] + ")" for p in people if p["id"] == i))
cur = next((p for p in people if p["id"] == sel), {})
k = f"p{sel or 'new'}_"

st.subheader("Bilgiler" if sel else "Yeni personel")
name = st.text_input("Ad soyad", value=cur.get("full_name", ""), key=k + "name",
                     help="Kaydedilirken otomatik BÜYÜK HARF yapılır.")
role = st.selectbox("Rol", ROLES, index=ROLES.index(cur.get("role", ROLE_OILER)), key=k + "role")
allowed_status = STATUSES if role == ROLE_OILER else (STATUS_FIXED,)
cur_status = cur.get("status", STATUS_FIXED)
status = st.selectbox("Durum", allowed_status,
                      index=allowed_status.index(cur_status) if cur_status in allowed_status else 0,
                      key=k + "status" + role)

ship_id = yard_ship = None
shift_days, yard_days = [], []

if status == STATUS_FIXED:
    ship_id = st.selectbox("Mevcut gemi", ship_ids, key=k + "ship",
                           index=ship_ids.index(cur.get("ship_id")) if cur.get("ship_id") in ship_ids else 0,
                           format_func=lambda i: "Seçiniz" if i is None else ship_name[i])
    shift_days = st.multiselect("Vardiya günleri (en fazla 3, ardışık olmayan)", list(range(7)),
                                default=list(cur.get("shift_days") or []), key=k + "shift",
                                format_func=weekday_label)
elif status == STATUS_RELIEF:
    st.caption("İzincinin sabit vardiya günü yoktur; izin alan personelin yerine öneriyle gönderilir.")
    ship_id = st.selectbox("Mevcut gemi (varsa)", ship_ids, key=k + "ship",
                           index=ship_ids.index(cur.get("ship_id")) if cur.get("ship_id") in ship_ids else 0,
                           format_func=lambda i: "Yok" if i is None else ship_name[i])
else:
    label = "8-5 (08:00-17:00) günleri" if status == STATUS_YARD_DAY else "Nöbet günleri"
    yard_days = st.multiselect(label, list(range(7)), default=list(cur.get("yard_days") or []),
                               key=k + "yard", format_func=weekday_label)
    if status == STATUS_YARD_WATCH:
        yard_ship = st.selectbox("Nöbet tutulan gemi", ship_ids, key=k + "yship",
                                 index=ship_ids.index(cur.get("yard_ship_id")) if cur.get("yard_ship_id") in ship_ids else 0,
                                 format_func=lambda i: "Seçiniz" if i is None else ship_name[i])

off_options = list(range(7))
weekly_off = st.selectbox("Haftalık izin günü", off_options, key=k + "off",
                          index=cur.get("weekly_off") if cur.get("weekly_off") is not None else 6,
                          format_func=weekday_label)

history_ids = []
if role == ROLE_OILER:
    own_hist = [h["ship_id"] for h in history_rows if h["personnel_id"] == sel]
    history_ids = st.multiselect("Daha önce görev yaptığı gemiler", [s["id"] for s in ships],
                                 default=own_hist, key=k + "hist", format_func=lambda i: ship_name[i])
    # Aynı makine tipini kullanan gemiler otomatik ilişkili sayılır
    machines_of = {}
    for l in machine_links:
        machines_of.setdefault(l["ship_id"], set()).add(l["machine_type_id"])
    used = set().union(*[machines_of.get(s, set()) for s in history_ids]) if history_ids else set()
    related = [ship_name[s["id"]] for s in ships
               if s["id"] not in history_ids and machines_of.get(s["id"], set()) & used]
    if related:
        st.info("Aynı makine tipi nedeniyle otomatik ilişkili gemiler: " + ", ".join(related))

active = st.checkbox("Aktif", value=cur.get("active", True), key=k + "active")

# ---------------- Kaydet / Sil ----------------
c1, c2 = st.columns(2)
if c1.button("Kaydet", type="primary", use_container_width=True):
    with guarded():
        full_name = validate_name(name)
        days = validate_shift_days(shift_days) if status == STATUS_FIXED else ()
        if status == STATUS_FIXED:
            if ship_id is None:
                raise ValidationError("Sabit personel için mevcut gemi seçilmelidir.")
            if not days:
                raise ValidationError("Sabit personel için en az bir vardiya günü seçilmelidir.")
        off = validate_weekly_off(weekly_off, days)
        ydays = ()
        if status in (STATUS_YARD_DAY, STATUS_YARD_WATCH):
            ydays = validate_yard_days(yard_days, off)
            if status == STATUS_YARD_WATCH and yard_ship is None:
                raise ValidationError("Nöbet için gemi seçilmelidir.")
        repo.save_person({
            "full_name": full_name, "role": role, "status": status, "shift_days": list(days),
            "weekly_off": off, "ship_id": ship_id, "yard_days": list(ydays),
            "yard_ship_id": yard_ship, "active": active}, history_ids, id_=sel)
        flash(f"{full_name} kaydedildi.")
        st.rerun()

if sel:
    confirm = c2.checkbox("Silmeyi onaylıyorum", key=k + "conf")
    if c2.button("Personeli sil", disabled=not confirm, use_container_width=True):
        with guarded():
            repo.delete_person(sel)
            flash("Personel silindi.")
            st.rerun()

# ---------------- Liste ----------------
st.subheader("Tüm personel")
if people:
    rows = []
    for p in people:
        sd, off = list(p.get("shift_days") or []), p.get("weekly_off")
        rest = [WEEKDAYS[i] for i in range(7) if i not in sd and i != off] if p["status"] == STATUS_FIXED else []
        rows.append({
            "Ad soyad": p["full_name"], "Rol": p["role"], "Durum": p["status"],
            "Gemi": ship_name.get(p.get("ship_id") or p.get("yard_ship_id"), "—"),
            "Vardiya / tersane günleri": ", ".join(WEEKDAYS[i] for i in (sd or list(p.get("yard_days") or []))) or "—",
            "Haftalık izin": WEEKDAYS[off] if off is not None else "—",
            "Hafta izinli": ", ".join(rest) or "—", "Aktif": "Evet" if p["active"] else "Hayır"})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
else:
    st.info("Henüz personel yok.")
