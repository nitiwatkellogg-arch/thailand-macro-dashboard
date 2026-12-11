"""Streamlit entry point for the Thailand Macroeconomic & International Finance Monitor.

Embeds the existing static dashboard (web/) inside Streamlit, so the hosted version is
identical to the local one (`python dashboard.py serve`). No data is fetched here: the page
shows whatever web/data.js holds from the last `python dashboard.py refresh` that was pushed.

Run locally:   streamlit run streamlit_app.py
"""
from __future__ import annotations

import re
from pathlib import Path

import streamlit as st

WEB_DIR = Path(__file__).parent / "web"

st.set_page_config(
    page_title="Thailand Macro & International Finance Monitor",
    page_icon="🇹🇭",
    layout="wide",
)

# Trim Streamlit's default padding so the embedded dashboard uses the full width.
st.markdown(
    "<style>.block-container{padding:0.5rem 0.5rem 0 0.5rem;max-width:100%}"
    "header[data-testid='stHeader']{height:0}</style>",
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def build_page(mtimes: tuple) -> str:
    """Inline styles.css, plotly, data.js and app.js into index.html (cache keyed on file mtimes)."""
    html = (WEB_DIR / "index.html").read_text(encoding="utf-8")

    def read(rel: str) -> str:
        return (WEB_DIR / rel).read_text(encoding="utf-8")

    html = html.replace('<link rel="stylesheet" href="styles.css">', f"<style>\n{read('styles.css')}\n</style>")

    def inline_script(m: re.Match) -> str:
        # escape any literal "</script" inside the inlined JS so it cannot close the tag early
        return "<script>\n" + read(m.group(1)).replace("</script", "<\\/script") + "\n</script>"

    return re.sub(r'<script src="([^"]+)"></script>', inline_script, html)


files = ("index.html", "styles.css", "data.js", "app.js", "vendor/plotly-2.35.2.min.js")
page = build_page(tuple((WEB_DIR / f).stat().st_mtime for f in files))
# st.iframe with height="content" auto-sizes the frame to the full dashboard page.
st.iframe(page, height="content")
