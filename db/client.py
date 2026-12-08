"""Supabase istemcisi. Anahtarlar yalnızca st.secrets / ortam değişkeninden okunur."""
from __future__ import annotations

import os

from core.errors import AppError


def make_client(url: str, key: str):
    try:
        from supabase import create_client
        return create_client(url, key)
    except Exception as exc:  # noqa: BLE001
        raise AppError("ERR-PLN-001", str(exc)) from exc


def read_credentials() -> tuple:
    """Önce Streamlit secrets, sonra ortam değişkenleri."""
    url = key = None
    try:
        import streamlit as st
        url = st.secrets.get("SUPABASE_URL")
        key = st.secrets.get("SUPABASE_KEY")
    except Exception:  # noqa: BLE001 - secrets dosyası yoksa
        pass
    url = url or os.environ.get("SUPABASE_URL")
    key = key or os.environ.get("SUPABASE_KEY")
    if not url or not key:
        raise AppError("ERR-PLN-001", "SUPABASE_URL / SUPABASE_KEY tanımlı değil (secrets.toml).")
    return url, key
