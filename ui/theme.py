"""Sade, denizcilik temalı görünüm. Mobilde de okunaklı."""
import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Manrope', sans-serif; }
h1 { font-weight: 700; letter-spacing: -0.02em; }
h2, h3 { font-weight: 600; letter-spacing: -0.01em; }
div[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 10px; }
.block-container { padding-top: 2.2rem; max-width: 1100px; }
.pp-badge { display: inline-block; padding: 2px 10px; border-radius: 999px; font-size: 0.82rem;
            font-weight: 600; background: #E1E9ED; color: #0E2230; }
.pp-badge.arefe { background: #F6E3B4; }
.pp-badge.bayram { background: #F3C7B8; }
.pp-scroll { overflow-x: auto; border: 1px solid #C9D5DB; border-radius: 10px; background: #fff; }
table.pp-grid { border-collapse: collapse; width: max-content; min-width: 100%; font-size: 0.78rem; }
.pp-grid th, .pp-grid td { border: 1px solid #E1E9ED; padding: 4px 6px; text-align: center; white-space: nowrap; }
.pp-grid th { background: #F3F6F7; font-weight: 600; }
.pp-grid th.arefe { background: #F6E3B4; }
.pp-grid th.bayram { background: #F3C7B8; }
.pp-grid th.weekend { background: #E1E9ED; }
.pp-grid td:first-child, .pp-grid th:first-child { position: sticky; left: 0; text-align: left;
  background: #F3F6F7; font-weight: 600; z-index: 1; min-width: 150px; }
.c-shift { background: #CFE3EC; } .c-assigned { background: #BFE0C9; } .c-watch { background: #CDE6E2; }
.c-yard { background: #DCD6EA; } .c-leave { background: #F6D5C8; } .c-exit { background: #EDE5C4; }
.c-off { background: #E6E6E6; } .c-rest { background: #F4F4F4; } .c-free { background: #fff; }
.pp-legend span { display: inline-block; padding: 2px 8px; margin: 2px 6px 2px 0; border-radius: 6px;
  font-size: 0.78rem; border: 1px solid #C9D5DB; }
@media (max-width: 640px) {
  .block-container { padding: 1rem 0.8rem 3rem; }
  h1 { font-size: 1.6rem; }
}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
