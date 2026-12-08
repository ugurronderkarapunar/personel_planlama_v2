"""Sayfalar arası ortak yardımcılar: bağlantı, hata gösterimi, mesajlar."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import date

import streamlit as st

from core.constants import WEEKDAYS
from core.errors import ERROR_CODES, AppError, ValidationError, configure_sink, log_error
from core.holidays_tr import HolidayCalendar
from db.client import make_client, read_credentials
from db.repo import Repo
from services.context_builder import build_context, load_calendar

DAY_TYPE_LABEL = {"normal": "Normal gün", "arefe": "Arefe", "bayram": "Bayram / resmi tatil"}


def show_error(exc: BaseException) -> None:
    """Hatayı loglar ve ekranda hata kodunu gösterir."""
    if isinstance(exc, ValidationError):
        log_error(exc.code, exc.message)
        st.warning(exc.message)
        return
    code = exc.code if isinstance(exc, AppError) else "ERR-PLN-010"
    detail = exc.detail if isinstance(exc, AppError) else str(exc)
    ref = log_error(code, detail, exc)
    st.error(f"**{code}**: {ERROR_CODES[code]}. Kayıt no: `{ref}`")
    if detail:
        with st.expander("Hata ayrıntısı"):
            st.code(detail)


@contextmanager
def guarded():
    """Blok içindeki hataları kodlu olarak gösterir. Streamlit'in rerun/stop sinyallerine dokunmaz."""
    try:
        yield
    except Exception as exc:  # noqa: BLE001
        show_error(exc)


def fetch(*fns):
    """Veri okur. Hata olursa kodlu mesajı gösterir ve sayfayı DURDURUR (yarım sayfa çizilmez)."""
    try:
        results = [fn() for fn in fns]
    except Exception as exc:  # noqa: BLE001
        show_error(exc)
        st.stop()
    return results[0] if len(results) == 1 else results


@st.cache_resource(show_spinner="Veritabanına bağlanılıyor…")
def _repo() -> Repo:
    url, key = read_credentials()
    repo = Repo(make_client(url, key))
    configure_sink(repo.log_error)
    return repo


def get_repo() -> Repo:
    try:
        return _repo()
    except Exception as exc:  # noqa: BLE001
        show_error(exc)
        st.info("Supabase bilgileri `.streamlit/secrets.toml` içinde tanımlı olmalıdır (README'ye bakın).")
        st.stop()


def get_calendar() -> HolidayCalendar:
    """Önce veritabanındaki takvim, yoksa config/holidays.json."""
    try:
        return load_calendar(get_repo())
    except Exception as exc:  # noqa: BLE001
        show_error(exc)
        return HolidayCalendar()


def load_ctx():
    """Veritabanındaki güncel veriden kural bağlamı kurar."""
    try:
        return build_context(get_repo(), get_calendar())
    except Exception as exc:  # noqa: BLE001
        show_error(exc)
        st.stop()


def flash(msg: str) -> None:
    st.session_state["_flash"] = msg


def show_flash() -> None:
    msg = st.session_state.pop("_flash", None)
    if msg:
        st.success(msg)


def fmt_date(d: date) -> str:
    return f"{d:%d.%m.%Y} {WEEKDAYS[d.weekday()]}"


def weekday_options():
    return list(range(7))


def weekday_label(i: int) -> str:
    return WEEKDAYS[i]


def day_badge(day_type: str) -> str:
    cls = day_type if day_type in ("arefe", "bayram") else ""
    return f'<span class="pp-badge {cls}">{DAY_TYPE_LABEL[day_type]}</span>'


def fmt_ts(value) -> str:
    """Supabase zaman damgasını İstanbul saatine çevirip gün.ay.yıl saat:dakika yazar."""
    from datetime import datetime
    from zoneinfo import ZoneInfo
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt.astimezone(ZoneInfo("Europe/Istanbul")).strftime("%d.%m.%Y %H:%M")
    except Exception:  # noqa: BLE001
        return str(value)[:16]
