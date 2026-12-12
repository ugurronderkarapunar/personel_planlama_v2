"""Kullanıcılar: yalnızca proje yöneticisi. Hesap açma, düzenleme, pasifleştirme, şifre sıfırlama ve silme."""
import pandas as pd
import streamlit as st

from core.access import KNOWN_ROLES, validate_scopes
from services.accounts import clear_password, create_account, delete_account
from ui.auth_ui import current_user, require_admin
from ui.common import fetch, flash, get_repo, guarded, show_flash

require_admin()
repo = get_repo()
show_flash()
st.title("Kullanıcılar")
me = current_user() or {}


def ordered(roles):
    return sorted(set(roles), key=list(KNOWN_ROLES).index)


st.subheader("Yeni hesap")
st.caption("Hesap açılır; kişi ilk girişte e-posta ve kendi şifresiyle kayıt olur. "
           "Yönettiği roller otomatik olarak görülebilir listesine eklenir.")
with st.form("yeni_hesap", clear_on_submit=True):
    username = st.text_input("Kullanıcı adı")
    display = st.text_input("Ad soyad")
    email = st.text_input("E-posta (şifre sıfırlama için)")
    manages = st.multiselect("Yönettiği roller", list(KNOWN_ROLES))
    views_extra = st.multiselect("Ayrıca görebildiği roller (salt okunur)", list(KNOWN_ROLES))
    if st.form_submit_button("Hesabı aç", type="primary"):
        with guarded():
            create_account(repo, username, display, email, manages=manages,
                           views=ordered(set(manages) | set(views_extra)))
            flash(f"Hesap açıldı: {username.strip().lower()}")
            st.rerun()

rows = fetch(repo.users)
st.subheader("Hesaplar")
if rows:
    st.dataframe(pd.DataFrame([{
        "Kullanıcı adı": r["username"], "Ad soyad": r.get("display_name", ""),
        "E-posta": r.get("email") or "—",
        "Yönettiği": ", ".join(r.get("manages") or []) or "—",
        "Görebildiği": ", ".join(r.get("views") or []) or "—",
        "Yönetici": "Evet" if r.get("is_admin") else "",
        "Aktif": "Evet" if r.get("active", True) else "Hayır",
        "Kayıt": "Tamamlandı" if r.get("password_hash") else "Bekliyor",
    } for r in rows]), hide_index=True)

    st.subheader("Düzenle")
    names = {r["id"]: f"{r.get('display_name') or r['username']} ({r['username']})" for r in rows}
    target_id = st.selectbox("Hesap", list(names), format_func=lambda i: names[i], key="edit_target")
    cur = next(r for r in rows if r["id"] == target_id)
    is_self = target_id == me.get("id")
    with st.form(f"edit_{target_id}"):
        display_e = st.text_input("Ad soyad", value=cur.get("display_name") or "")
        email_e = st.text_input("E-posta", value=cur.get("email") or "")
        manages_e = st.multiselect("Yönettiği roller", list(KNOWN_ROLES), default=cur.get("manages") or [])
        views_e = st.multiselect("Görebildiği roller", list(KNOWN_ROLES), default=cur.get("views") or [])
        active_e = st.checkbox("Aktif", value=cur.get("active", True), disabled=is_self)
        admin_e = st.checkbox("Proje yöneticisi", value=bool(cur.get("is_admin")), disabled=is_self,
                              help="Kendi yönetici yetkinizi buradan kaldıramazsınız.")
        if st.form_submit_button("Değişiklikleri kaydet", type="primary"):
            with guarded():
                merged = ordered(set(views_e) | set(manages_e))
                errors = validate_scopes(manages_e, merged)
                if errors:
                    raise ValueError(" ".join(errors))
                repo.update_user(target_id, {
                    "display_name": display_e.strip(), "email": email_e.strip(),
                    "manages": list(manages_e), "views": merged,
                    "active": True if is_self else bool(active_e),
                    "is_admin": True if is_self else bool(admin_e),
                })
                flash(f"{names[target_id]} güncellendi.")
                st.rerun()

    st.subheader("Şifre ve silme")
    st.caption("Şifre sıfırlandığında kullanıcı bir sonraki girişte yeni şifresini kendisi belirler.")
    c1, c2 = st.columns(2)
    if c1.button("Şifreyi sıfırla", disabled=is_self):
        with guarded():
            clear_password(repo, target_id)
            flash(f"{names[target_id]}: şifre sıfırlandı; bir sonraki girişte yeniden kayıt olacak.")
            st.rerun()
    confirm = st.checkbox(f"{names[target_id]} hesabını kalıcı olarak sil", key="del_confirm",
                          disabled=is_self, help="Silinen hesap geri getirilemez.")
    if c2.button("Hesabı sil", disabled=is_self or not confirm, type="secondary"):
        with guarded():
            delete_account(repo, me["id"], target_id)
            flash(f"Hesap silindi: {names[target_id]}")
            st.rerun()
    if is_self:
        st.caption("Kendi hesabınızı silemez, pasifleştiremez ya da yönetici yetkinizi kaldıramazsınız.")
