"""Kullanıcılar: yalnızca proje yöneticisi. Hesap açma, yetki atama, şifre sıfırlama, pasifleştirme."""
import pandas as pd
import streamlit as st

from core.access import KNOWN_ROLES
from services.accounts import clear_password, create_account
from ui.auth_ui import current_user
from ui.common import flash, get_repo, guarded, show_flash

repo = get_repo()
show_flash()
st.title("Kullanıcılar")

me = current_user() or {}
if not me.get("is_admin"):
    st.error("Bu sayfa yalnızca proje yöneticisine açıktır.")
    st.stop()

st.subheader("Yeni hesap")
st.caption("Hesap açılır; kullanıcı ilk girişte kendi şifresini belirler. Yönettiği roller otomatik olarak "
           "görülebilir listesine eklenir.")
with st.form("yeni_hesap", clear_on_submit=True):
    username = st.text_input("Kullanıcı adı")
    display = st.text_input("Ad soyad")
    email = st.text_input("E-posta (şifre sıfırlama için)")
    manages = st.multiselect("Yönettiği roller", list(KNOWN_ROLES))
    views_extra = st.multiselect("Ayrıca görebildiği roller (salt okunur)", list(KNOWN_ROLES))
    if st.form_submit_button("Hesabı aç", type="primary"):
        views = sorted(set(manages) | set(views_extra), key=list(KNOWN_ROLES).index)
        with guarded():
            create_account(repo, username, display, email, manages=manages, views=views)
            flash(f"Hesap açıldı: {username.strip().lower()}. İlk girişte şifresini kendisi belirleyecek.")
            st.rerun()

st.subheader("Hesaplar")
rows = repo.users()
if rows:
    st.dataframe(pd.DataFrame([{
        "Kullanıcı adı": r["username"], "Ad soyad": r.get("display_name", ""),
        "Yönettiği": ", ".join(r.get("manages") or []) or "—",
        "Görebildiği": ", ".join(r.get("views") or []) or "—",
        "Yönetici": "Evet" if r.get("is_admin") else "",
        "Aktif": "Evet" if r.get("active", True) else "Hayır",
        "Şifre": "Belirlenmedi (ilk girişte)" if not r.get("password_hash") else "Belirlendi",
    } for r in rows]), hide_index=True)

    st.subheader("Şifre sıfırlama ve pasifleştirme")
    st.caption("Şifre sıfırlandığında kullanıcı bir sonraki girişte yeni şifresini kendisi belirler.")
    names = {r["id"]: r["username"] for r in rows if r["id"] != me.get("id")}
    if names:
        target = st.selectbox("Hesap", list(names), format_func=lambda i: names[i])
        c1, c2 = st.columns(2)
        if c1.button("Şifreyi sıfırla"):
            with guarded():
                clear_password(repo, target)
                flash(f"{names[target]}: şifre sıfırlandı. Bir sonraki girişte yeni şifre belirlenecek.")
                st.rerun()
        current = next(r for r in rows if r["id"] == target)
        label = "Etkinleştir" if not current.get("active", True) else "Pasifleştir"
        if c2.button(label):
            with guarded():
                repo.update_user(target, {"active": not current.get("active", True)})
                flash(f"{names[target]}: {label.lower()}.")
                st.rerun()
