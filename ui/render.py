"""Ortak görünüm bileşenleri: tablo/kart geçişi ve renkli takvim ızgarası."""
from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from core.grid import CODES


def records(rows: list, title_key: str, key: str = "view") -> None:
    """Kayıtları tablo (bilgisayar) veya kart (telefon) olarak gösterir."""
    if not rows:
        return
    mode = st.radio("Görünüm", ["Tablo", "Kart"], horizontal=True, key="mode_" + key,
                    label_visibility="collapsed")
    if mode == "Tablo":
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        return
    for r in rows:
        with st.container(border=True):
            st.markdown(f"**{r[title_key]}**")
            lines = [f"{k}: {v}" for k, v in r.items() if k != title_key and v not in ("", "—", None)]
            if lines:
                st.caption("  \n".join(lines))


def grid_html(headers: list, rows: list) -> str:
    """headers: [(metin, tür)] tür: normal|arefe|bayram|weekend. rows: [(isim, [(kod, metin)])]."""
    head = "<th>Personel</th>" + "".join(
        f'<th class="{html.escape(kind)}">{html.escape(label)}</th>' for label, kind in headers)
    body = ""
    for name, cells in rows:
        tds = "".join(f'<td class="c-{html.escape(code)}">{html.escape(text)}</td>' for code, text in cells)
        body += f"<tr><td>{html.escape(name)}</td>{tds}</tr>"
    return f'<div class="pp-scroll"><table class="pp-grid"><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'


def legend_html(extra: dict | None = None) -> str:
    chips = "".join(f'<span class="c-{code}">{html.escape(label)}</span>' for code, label in CODES.items()
                    if code != "free")
    if extra:
        chips += "".join(f'<span>{html.escape(k)} = {html.escape(v)}</span>' for k, v in extra.items())
    return f'<div class="pp-legend">{chips}</div>'
