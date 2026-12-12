"""Giriş ekranı: isim seçimi, ilk giriş şifresi, kilit, e-posta ile sıfırlama (arayüz katmanı)."""
from datetime import datetime
from pathlib import Path

import streamlit as st

from core.access import KNOWN_ROLES
from services.accounts import (FIRST_LOGIN, authenticate, complete_reset, create_account, register,
                               request_reset, set_password, verify_reset_code)
from services.mailer import make_sender

SESSION_KEY = "auth_user"
ASSETS = Path(__file__).resolve().parent.parent / "assets"
LOGO_NAMES = ("sehir_hatlari_logo.png", "logo.png")   # hangisi varsa o kullanılır


def show_logo(width: int = 240) -> None:
    """Logo varsa gösterilir (assets/sehir_hatlari_logo.png). Yoksa hiçbir şey gösterilmez."""
    for name in LOGO_NAMES:
        path = ASSETS / name
        if path.exists():
            st.image(str(path), width=width)
            return


def require_admin() -> None:
    """Yönetici olmayan kullanıcı için sayfayı durdurur."""
    if not (current_user() or {}).get("is_admin"):
        st.error("Bu sayfa yalnızca proje yöneticisine açıktır.")
        st.stop()


def current_user():
    """Oturumdaki kullanıcı (şifre özeti hariç) veya None."""
    return st.session_state.get(SESSION_KEY)


def _store(row: dict) -> None:
    st.session_state[SESSION_KEY] = {k: v for k, v in row.items()
                                     if k not in ("password_hash", "reset_digest")}


def logout() -> None:
    st.session_state.pop(SESSION_KEY, None)
    st.rerun()


def _mail_sender():
    """Gizli ayarlardaki [email] bölümünden gönderici. Ayar yoksa None."""
    try:
        cfg = dict(st.secrets.get("email", {}))
    except Exception:  # noqa: BLE001
        return None
    if not cfg:
        return None
    try:
        return make_sender(cfg)
    except ValueError:
        return None


def require_login(repo) -> bool:
    """True: oturum açık. False: giriş/kurulum/sıfırlama ekranı gösterildi."""
    if not repo.users():
        _first_setup(repo)
        return False
    me = current_user()
    if me is None:
        _login_screen(repo)
        return False
    row = repo.user_by_username(me["username"])
    if row is None or not row.get("active", True):
        st.session_state.pop(SESSION_KEY, None)
        st.warning("Oturumunuz sonlandı. Lütfen yeniden giriş yapın.")
        return False
    _store(row)
    return True


def _login_screen(repo) -> None:
    show_logo()
    st.title("Giriş")
    people = [u for u in repo.users() if u.get("active", True)]
    if not people:
        st.error("Aktif kullanıcı yok. Proje yöneticinize başvurun.")
        return
    names = {u["username"]: u.get("display_name") or u["username"] for u in people}
    with st.form("login"):
        username = st.selectbox("Adınızı seçin", list(names), format_func=lambda k: names[k])
        password = st.text_input("Şifre", type="password",
                                 help="Şifre büyük-küçük harf duyarlıdır (en az 4 karakter).")
        if st.form_submit_button("Giriş yap", type="primary"):
            row, msg = authenticate(repo, username, password, datetime.now())
            if msg == FIRST_LOGIN:
                st.session_state["first_login_user"] = username
                st.rerun()
            elif row is None:
                st.error(msg)
            else:
                _store(row)
                st.rerun()
    if st.session_state.get("first_login_user"):
        _first_login_form(repo, st.session_state["first_login_user"])
    _forgot_password(repo, names)


def _first_login_form(repo, username: str) -> None:
    """Önceden tanımlı hesabın ilk kaydı: e-posta ve şifre. Şifre büyük-küçük harf duyarlıdır."""
    row = repo.user_by_username(username) or {}
    st.subheader(f"Kayıt ol: {row.get('display_name') or username}")
    st.info("Hesabınızı e-posta adresiniz ve bir şifre ile etkinleştirin. Şifre en az 4 karakter olmalı ve "
            "büyük-küçük harf duyarlıdır. Şifre sıfırlama için e-posta adresiniz kullanılacaktır.")
    with st.form("register"):
        email = st.text_input("E-posta adresiniz")
        p1 = st.text_input("Şifre", type="password")
        p2 = st.text_input("Şifre (tekrar)", type="password")
        if st.form_submit_button("Kaydı tamamla", type="primary"):
            if p1 != p2:
                st.error("Şifreler eşleşmiyor.")
            else:
                try:
                    register(repo, username, email, p1)
                    st.session_state.pop("first_login_user", None)
                    _store(repo.user_by_username(username))
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))


def _forgot_password(repo, names: dict) -> None:
    with st.expander("Şifremi unuttum"):
        sender = _mail_sender()
        if sender is None:
            st.warning("E-posta ayarı yapılmamış. Yönetici hesabınızdan şifre sıfırlaması isteyin.")
            return
        username = st.selectbox("Hesabınız", list(names), format_func=lambda k: names[k], key="fp_user")
        if st.button("Doğrulama kodu gönder", key="fp_send"):
            try:
                request_reset(repo, sender, username, datetime.now())
                st.session_state["fp_pending"] = username
                st.success("Kod e-posta adresinize gönderildi (10 dakika geçerli).")
            except ValueError as exc:
                st.error(str(exc))
            except Exception:  # noqa: BLE001
                st.error("E-posta gönderilemedi. Ayarları kontrol edin.")
        if st.session_state.get("fp_pending") == username:
            with st.form("fp_verify"):
                code = st.text_input("E-postadaki 4 haneli kod", max_chars=4)
                if st.form_submit_button("Kodu doğrula"):
                    ok, msg = verify_reset_code(repo, username, code, datetime.now())
                    if ok:
                        st.session_state["fp_verified"] = username
                    else:
                        st.error(msg)
            if st.session_state.get("fp_verified") == username:
                with st.form("fp_new"):
                    p1 = st.text_input("Yeni şifre", type="password")
                    p2 = st.text_input("Yeni şifre (tekrar)", type="password")
                    if st.form_submit_button("Şifreyi değiştir", type="primary"):
                        if p1 != p2:
                            st.error("Şifreler eşleşmiyor.")
                        else:
                            try:
                                complete_reset(repo, username, p1)
                                for k in ("fp_pending", "fp_verified"):
                                    st.session_state.pop(k, None)
                                st.success("Şifreniz değiştirildi. Yeni şifrenizle giriş yapabilirsiniz.")
                            except ValueError as exc:
                                st.error(str(exc))


def _first_setup(repo) -> None:
    st.title("İlk kurulum")
    st.info("Henüz kullanıcı yok. Proje yöneticisi hesabını oluşturun. Bu ekran yalnızca hiç kullanıcı "
            "yokken görünür; hesabı hemen oluşturun.")
    with st.form("setup"):
        username = st.text_input("Kullanıcı adı")
        display = st.text_input("Ad soyad")
        email = st.text_input("E-posta (şifre sıfırlama için)")
        p1 = st.text_input("Şifre", type="password", help="En az 4 karakter; büyük-küçük harf duyarlı.")
        p2 = st.text_input("Şifre (tekrar)", type="password")
        if st.form_submit_button("Yönetici hesabını oluştur", type="primary"):
            if p1 != p2:
                st.error("Şifreler eşleşmiyor.")
            else:
                try:
                    row = create_account(repo, username, display, email, manages=list(KNOWN_ROLES),
                                         views=list(KNOWN_ROLES), is_admin=True)
                    set_password(repo, row["id"], p1)
                    st.success("Yönetici hesabı oluşturuldu. Şimdi giriş yapabilirsiniz.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))


def show_sidebar_user() -> None:
    me = current_user() or {}
    st.sidebar.caption(f"Giriş: {me.get('display_name') or me.get('username', '')}"
                       + (" (proje yöneticisi)" if me.get("is_admin") else ""))
    if st.sidebar.button("Çıkış yap", key="logout"):
        logout()
