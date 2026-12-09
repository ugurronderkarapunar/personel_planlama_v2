"""İzin kayıtları ve yıllık izin bakiyesi."""
from datetime import date, timedelta

import streamlit as st

from core.constants import LEAVE_TYPES, ROLE_OILER
from core.errors import ValidationError
from core.leave_balance import annual_days_used, remaining
from core.leave_impact import leave_impact
from core.schedule import iter_days
from core.validators import leave_day_count, validate_leave
from services.context_builder import load_rules
from ui.common import fetch, flash, fmt_date, get_calendar, get_repo, guarded, load_ctx, show_flash
from ui.render import records

repo = get_repo()
cal = get_calendar()
show_flash()
st.title("İzinler")

people, leaves = fetch(repo.personnel, repo.leaves)
by_id = {p["id"]: p for p in people}
if not people:
    st.info("İzin girmek için önce personel ekleyin.")
    st.stop()

tab_leave, tab_bal = st.tabs(["İzin kayıtları", "İzin bakiyesi"])

# ---------------- İzin kayıtları ----------------
with tab_leave:
    st.subheader("İzin ekle")
    pid = st.selectbox("Personel", [p["id"] for p in people],
                       format_func=lambda i: f'{by_id[i]["full_name"]} ({by_id[i]["role"]})')
    ltype = st.selectbox("İzin türü", LEAVE_TYPES)
    rng = st.date_input("İzin tarihleri (başlangıç ve bitiş)", value=(date.today(), date.today()),
                        format="DD.MM.YYYY")
    if isinstance(rng, (tuple, list)) and len(rng) == 2:
        start, end = rng
        st.caption(f"İzin süresi: **{leave_day_count(start, end)} gün** (hafta sonu ve bayramlar dahil)")
        special = [d for d in iter_days(start, end) if cal.day_type(d) != "normal"]
        if special:
            st.caption(f"Bu aralıkta {len(special)} bayram/arefe günü var.")
        back = st.date_input("İş başı tarihi", value=end + timedelta(days=1), key=f"back_{start}_{end}",
                             format="DD.MM.YYYY")
        impact = []
        with guarded():
            impact = leave_impact(pid, start, end, load_ctx())
        if impact:
            lack = [i for i in impact if i.shortfall > 0]
            days_txt = ", ".join(f"{i.day:%d.%m}" for i in lack)
            if lack:
                st.warning(f"Bu izin {impact[0].ship_name} gemisinde {len(impact)} günde eksik yaratıyor. "
                           f"{len(lack)} gün için uygun aday bulunamıyor: {days_txt}")
            else:
                st.info(f"Bu izin {impact[0].ship_name} gemisinde {len(impact)} günde eksik yaratıyor; "
                        "hepsi için uygun aday var.")
        else:
            st.caption("Bu izin vardiya eksikliği yaratmıyor.")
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
        records([{"Personel": by_id.get(l["personnel_id"], {}).get("full_name", "?"), "Tür": l["leave_type"],
                  "Başlangıç": l["start_date"], "Bitiş": l["end_date"], "İş başı": l["return_date"],
                  "Gün": l["day_count"]} for l in leaves], "Personel", key="leave")
        lid = st.selectbox("Silinecek izin", [l["id"] for l in leaves],
                           format_func=lambda i: next(
                               f'{by_id.get(l["personnel_id"], {}).get("full_name", "?")} {l["start_date"]} - {l["end_date"]}'
                               for l in leaves if l["id"] == i))
        if st.checkbox("Silmeyi onaylıyorum") and st.button("İzni sil"):
            with guarded():
                repo.delete_leave(lid)
                flash("İzin silindi.")
                st.rerun()
    else:
        st.caption("Henüz izin kaydı yok.")

# ---------------- İzin bakiyesi ----------------
with tab_bal:
    if not repo.table_exists("leave_balances"):
        st.error("İzin hakkı tablosu henüz oluşturulmamış. Supabase > SQL Editor'de "
                 "`supabase/migration_v2.sql` dosyasını çalıştırın.")
        st.stop()
    ctx = load_ctx()
    year = st.selectbox("Yıl", list(range(date.today().year - 1, date.today().year + 2)), index=1)
    entitled = {b["personnel_id"]: b["entitlement"] for b in repo.balances() if b["year"] == year}
    default = ctx.rules.annual_leave_default
    st.caption(f"Hak tanımlanmamış personelde varsayılan {default} gün kullanılır (Ayarlar sayfasından değişir). "
               "Yalnızca \"Yıllık\" türündeki izinler düşülür; yıl sınırını aşan izinler yıllara bölünür.")
    rows = []
    for p in sorted(ctx.people.values(), key=lambda p: p.name):
        hak = entitled.get(p.id, default)
        used = annual_days_used(ctx.leaves, p.id, year)
        left = remaining(hak, used)
        rows.append({"Personel": p.name, "Hak (gün)": hak, "Kullanılan": used,
                     "Kalan": left, "Durum": "Hak aşıldı" if left < 0 else ("Hak bitti" if left == 0 else "")})
    records(rows, "Personel", key="bal")

    st.subheader("Hak güncelle")
    who = st.selectbox("Personel", sorted(ctx.people), key="bal_who", format_func=lambda i: ctx.people[i].name)
    days = st.number_input("Yıllık izin hakkı (gün)", min_value=0, max_value=60, step=1,
                           value=int(entitled.get(who, default)), key=f"bal_days_{who}_{year}")
    if st.button("Hakkı kaydet", type="primary"):
        with guarded():
            repo.save_balance(who, year, int(days))
            flash("İzin hakkı kaydedildi.")
            st.rerun()
