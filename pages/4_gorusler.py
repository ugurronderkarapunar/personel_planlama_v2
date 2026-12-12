"""Görüşler: pörtföy sahibi kendi rolündeki personele kriter puanı, veto ve sorun uyarısı girer.

Yetki: yönetici yalnızca yönettiği rolde yazar; görebildiği diğer roller salt okunur görünür.
Proje yöneticisi her role yazar.
"""
import pandas as pd
import streamlit as st

from core.access import can_manage, can_view, user_from_row
from core.constants import ROLE_CAPTAIN, ROLE_ENGINEER
from core.scoring import ORDER, overall_score, validate_criteria
from ui.auth_ui import current_user
from ui.common import fetch, flash, get_repo, guarded, show_flash

CRITERIA_LABEL = {
    "uyum": "Çarkçı/kaptanla uyum",
    "is_bilgisi": "İş bilgisi",
    "gelis_gidis": "İşe geliş-gidiş saatleri",
    "portfoy_iliskisi": "Pörtföy sahibiyle ilişki (düşük ağırlık)",
}

repo = get_repo()
show_flash()
st.title("Görüşler")

me = current_user()
if not me:
    st.error("Oturum bulunamadı.")
    st.stop()
user = user_from_row(me)


def applicable(role: str) -> list:
    """Bu rol için geçerli kriterler (zabitanda uyum kriteri yok)."""
    if role in (ROLE_CAPTAIN, ROLE_ENGINEER):
        return [k for k in ORDER if k != "uyum"]
    return list(ORDER)


people_all, manager_rows, veto_rows, flag_rows = fetch(repo.personnel, repo.manager_scores, repo.vetoes, repo.person_flags)
people = [p for p in people_all if p.get("active", True) and p.get("deleted_at") is None]
visible = [p for p in people if can_view(user, p["role"])]
scores = {r["person_id"]: r for r in manager_rows}
vetoes = {r["person_id"]: r for r in veto_rows if r.get("active", True)}
flags_open = {}
for f in flag_rows:
    if f.get("active", True):
        flags_open[f["person_id"]] = flags_open.get(f["person_id"], 0) + 1

if user.is_admin:
    st.caption(f"Giriş: {user.display_name} (proje yöneticisi). Tüm roller görünür ve puanlanabilir.")
else:
    st.caption(f"Giriş: {user.display_name}. Yönettiğiniz roller: {', '.join(user.manages) or '—'}. "
               f"Görebildiğiniz roller: {', '.join(user.views) or '—'}.")

mine = [p for p in visible if can_manage(user, p["role"])]
others = [p for p in visible if not can_manage(user, p["role"])]

st.subheader("Puanlama ve veto (yönettiğiniz roller)")
if not mine:
    st.info("Yönettiğiniz rolde personel yok ya da size bir rol atanmamış.")
for p in mine:
    pid = p["id"]
    row = scores.get(pid, {})
    current = {k: row.get(k) for k in ORDER}
    s = overall_score(p["role"], current)
    summary = (f"{p['full_name']} ({p['role']}) — puan: {s:.2f}" if s is not None
               else f"{p['full_name']} ({p['role']}) — puansız")
    if pid in vetoes:
        summary += " — VETO"
    if flags_open.get(pid):
        summary += f" — {flags_open[pid]} sorun uyarısı"
    with st.expander(summary):
        with st.form(f"puan_{pid}"):
            values = {}
            for k in applicable(p["role"]):
                options = [None, 1, 2, 3, 4, 5]
                values[k] = st.radio(CRITERIA_LABEL[k], options, horizontal=True, index=options.index(current[k]),
                                     format_func=lambda v: "—" if v is None else str(v), key=f"{pid}_{k}")
            veto = st.checkbox("Bu personeli veto et (önerilmesin)", value=pid in vetoes, key=f"veto_{pid}",
                               help="Veto kalıcı değildir; istediğiniz zaman kaldırabilirsiniz. "
                                    "Veto varsa puan ne olursa olsun önerilmez.")
            note = st.text_input("Sorun uyarısı (isteğe bağlı; yalnızca bilgi verir, önerilmeyi engellemez)",
                                 key=f"note_{pid}")
            if st.form_submit_button("Kaydet", type="primary"):
                with guarded():
                    crit = {k: v for k, v in values.items() if v is not None}
                    validate_criteria(crit)
                    repo.set_manager_scores(pid, user.username, crit)
                    repo.set_veto(pid, user.username, veto)
                    if note.strip():
                        repo.add_person_flag(pid, None, user.username, note)
                    flash(f"{p['full_name']} kaydedildi.")
                    st.rerun()

st.subheader("Diğer roller (salt okunur)")
if others:
    st.dataframe(pd.DataFrame([{
        "Ad soyad": p["full_name"], "Rol": p["role"],
        "Puan": (f"{overall_score(p['role'], {k: scores.get(p['id'], {}).get(k) for k in ORDER}):.2f}"
                 if overall_score(p["role"], {k: scores.get(p["id"], {}).get(k) for k in ORDER}) is not None else "—"),
        "Veto": "Evet" if p["id"] in vetoes else "",
    } for p in others]), hide_index=True)
else:
    st.caption("Görebildiğiniz başka rol yok.")
