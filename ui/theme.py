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
@media (max-width: 640px) {
  .block-container { padding: 1rem 0.8rem 3rem; }
  h1 { font-size: 1.6rem; }
}
</style>
"""


def inject_css() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
