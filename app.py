"""Personel Planlama: giriş noktası, giriş kapısı ve sayfa yönlendirme."""
import streamlit as st

st.set_page_config(page_title="Personel Planlama", page_icon="⚓", layout="wide")

from ui.theme import inject_css  # noqa: E402

inject_css()

from core.version import APP_VERSION, RELEASE_DATE, current_release_notes  # noqa: E402
from ui.auth_ui import current_user, require_login, show_sidebar_user  # noqa: E402
from ui.common import get_repo  # noqa: E402


def build_navigation(is_admin: bool):
    system = [
        st.Page("pages/13_ayarlar.py", title="Ayarlar", icon=":material/settings:"),
        st.Page("pages/7_yedek_hatalar.py", title="Yedek ve hatalar", icon=":material/backup:"),
    ]
    if is_admin:
        system.insert(0, st.Page("pages/17_kullanicilar.py", title="Kullanıcılar", icon=":material/manage_accounts:"))
    return st.navigation({
        "Planlama": [
            st.Page("pages/0_ozet.py", title="Özet", icon=":material/dashboard:", default=True),
            st.Page("pages/8_gunluk_durum.py", title="Günlük durum", icon=":material/today:"),
            st.Page("pages/9_takvim.py", title="Takvim", icon=":material/calendar_month:"),
            st.Page("pages/5_oneri.py", title="Öneri", icon=":material/assignment_ind:"),
            st.Page("pages/10_cok_gunlu_plan.py", title="Çok günlü plan", icon=":material/date_range:"),
            st.Page("pages/15_takas.py", title="Vardiya takası", icon=":material/swap_horiz:"),
        ],
        "Kayıtlar": [
            st.Page("pages/2_personel.py", title="Personel", icon=":material/groups:"),
            st.Page("pages/14_kisi.py", title="Kişi", icon=":material/person:"),
            st.Page("pages/1_gemi_makine.py", title="Gemi ve makine", icon=":material/directions_boat:"),
            st.Page("pages/3_izinler.py", title="İzinler", icon=":material/event_busy:"),
            st.Page("pages/4_gorusler.py", title="Görüşler", icon=":material/rate_review:"),
        ],
        "Raporlar": [
            st.Page("pages/6_saat_hesabi.py", title="Saat hesabı", icon=":material/schedule:"),
            st.Page("pages/11_raporlar.py", title="Excel / PDF", icon=":material/download:"),
            st.Page("pages/12_gecmis.py", title="Geçmiş", icon=":material/history:"),
            st.Page("pages/16_sapma.py", title="Sapma raporu", icon=":material/compare_arrows:"),
        ],
        "Sistem": system,
    })


try:
    repo = get_repo()
    if require_login(repo):
        show_sidebar_user()
        build_navigation(bool((current_user() or {}).get("is_admin"))).run()
finally:
    # Sürüm notu her sayfanın altında; sayfa st.stop() ile durdurulsa bile çizilir.
    st.divider()
    st.caption(f"Sürüm {APP_VERSION} ({RELEASE_DATE})")
    notes = current_release_notes()
    if notes:
        with st.expander("Sürüm notu"):
            st.markdown(notes)
