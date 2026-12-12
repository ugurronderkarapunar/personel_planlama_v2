"""Personel Planlama: giriş noktası, giriş kapısı ve sayfa yönlendirme."""
import streamlit as st

st.set_page_config(page_title="Personel Planlama", page_icon="⚓", layout="wide")

from ui.theme import inject_css  # noqa: E402

inject_css()

from core.access import can_open_page, user_from_row  # noqa: E402
from core.version import APP_VERSION, RELEASE_DATE, current_release_notes  # noqa: E402
from ui.auth_ui import current_user, require_login, show_sidebar_user  # noqa: E402
from ui.common import get_repo  # noqa: E402


def build_navigation(user):
    """Yönetici olmayanlara yalnızca izinli sayfalar gösterilir."""
    def P(path, title, icon, **kw):
        page = path.split("/")[-1][:-3]
        if can_open_page(user, page):
            return st.Page(path, title=title, icon=icon, **kw)
        return None

    def visible(items):
        return [p for p in items if p is not None]

    system = visible([
        P("pages/17_kullanicilar.py", "Kullanıcılar", ":material/manage_accounts:"),
        P("pages/13_ayarlar.py", "Ayarlar", ":material/settings:"),
        P("pages/7_yedek_hatalar.py", "Yedek ve hatalar", ":material/backup:"),
    ])
    return st.navigation({
        "Planlama": visible([
            P("pages/0_ozet.py", "Özet", ":material/dashboard:", default=True),
            P("pages/8_gunluk_durum.py", "Günlük durum", ":material/today:"),
            P("pages/9_takvim.py", "Takvim", ":material/calendar_month:"),
            P("pages/5_oneri.py", "Öneri", ":material/assignment_ind:"),
            P("pages/10_cok_gunlu_plan.py", "Çok günlü plan", ":material/date_range:"),
            P("pages/15_takas.py", "Vardiya takası", ":material/swap_horiz:"),
        ]),
        "Kayıtlar": visible([
            P("pages/2_personel.py", "Personel", ":material/groups:"),
            P("pages/14_kisi.py", "Kişi", ":material/person:"),
            P("pages/1_gemi_makine.py", "Gemi ve makine", ":material/directions_boat:"),
            P("pages/3_izinler.py", "İzinler", ":material/event_busy:"),
            P("pages/4_gorusler.py", "Görüşler", ":material/rate_review:"),
        ]),
        "Raporlar": visible([
            P("pages/6_saat_hesabi.py", "Saat hesabı", ":material/schedule:"),
            P("pages/11_raporlar.py", "Excel / PDF", ":material/download:"),
            P("pages/12_gecmis.py", "Geçmiş", ":material/history:"),
            P("pages/16_sapma.py", "Sapma raporu", ":material/compare_arrows:"),
        ]),
        "Sistem": system,
    })


def login_page():
    """Oturum açılmadan gösterilen tek sayfa. Navigasyon her zaman kurulur: aksi halde Streamlit
    pages/ klasöründeki tüm sayfaları giriş ekranında da gösterir ve bunlar oturumsuz açılabilir."""
    require_login(get_repo())


try:
    if current_user() is None:
        st.navigation([st.Page(login_page, title="Giriş", default=True)]).run()
    else:
        repo = get_repo()
        if require_login(repo):
            show_sidebar_user()
            build_navigation(user_from_row(current_user())).run()
        else:
            st.navigation([st.Page(login_page, title="Giriş", default=True)]).run()
finally:
    # Sürüm notu her sayfanın altında; sayfa st.stop() ile durdurulsa bile çizilir.
    st.divider()
    st.caption(f"Sürüm {APP_VERSION} ({RELEASE_DATE})")
    notes = current_release_notes()
    if notes:
        with st.expander("Sürüm notu"):
            st.markdown(notes)
