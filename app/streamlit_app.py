"""Pitwall dashboard. Run from the repo root: .venv-app/Scripts/python -m streamlit run app/streamlit_app.py --server.address localhost

Reads only the seven files in app/data. Nothing is simulated and nothing is downloaded.
"""

import sys
from pathlib import Path

APP = Path(__file__).resolve().parent
for folder in (APP, APP.parent / "src"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

import common  # noqa: E402
import streamlit as st  # noqa: E402

st.set_page_config(page_title="Pitwall", page_icon="🏁", layout="wide")
common.compact()
PAGES = [
    st.Page("views/replay.py", title="Race replay", icon="🏁", default=True),
    st.Page("views/stops.py", title="Was it a good lap to stop?", icon="⏱️", url_path="stops"),
    st.Page("views/results.py", title="The 2025 results", icon="📋", url_path="results-2025"),
    st.Page("views/method.py", title="Method and limits", icon="📖", url_path="method"),
]
st.navigation(PAGES, position="top").run()
with st.container(horizontal=True):  # phones fold the menu away, so the pages are listed here too
    for page in PAGES:
        st.page_link(page)
