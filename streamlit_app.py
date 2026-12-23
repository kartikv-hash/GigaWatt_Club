"""Gigawatt County on Streamlit.

The game (3D, layout, simulation, PDF and Excel export) runs in the visitor's browser from gigawatt_game.html.
Python serves it and, if an Anthropic API key is set, looks up county siting rules.
"""
import shutil
import tempfile
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

import county_rules

st.set_page_config(page_title="Gigawatt County", page_icon="⚡", layout="wide",
                   initial_sidebar_state="collapsed")

# Let the game fill the window.
st.markdown(
    """<style>
    header[data-testid="stHeader"], footer {display: none !important}
    .stApp, .stMain {overflow: hidden !important; background: #15181a}
    .block-container, .stMainBlockContainer {padding: 0 !important; max-width: 100% !important}
    [data-testid="stVerticalBlock"] {gap: 0 !important}
    iframe {display: block; width: 100vw !important; height: 100vh !important;
            height: 100dvh !important; border: 0}
    </style>""",
    unsafe_allow_html=True,
)

LOOKUPS_PER_VISIT = 5
LOOKUPS_PER_DAY = 100


def secret(name, default=""):
    try:
        return st.secrets.get(name, default)
    except Exception:  # no secrets file is a normal local setup
        return default


@st.cache_data(ttl=30 * 24 * 3600, show_spinner=False)
def cached_rules(county, state, model, _api_key):
    """One paid lookup per county every 30 days, shared by all visitors."""
    return county_rules.look_up(county, state, _api_key, model)


@st.cache_resource
def daily_count():
    return {"day": "", "used": 0}


def answer(request, api_key):
    """Turn a request from the game into the reply it is waiting for."""
    reply = {"id": str(request.get("id", ""))}
    try:
        county, state = county_rules.check_place(request.get("county"), request.get("state"))
        today = county_rules.today()
        count = daily_count()
        if count["day"] != today:
            count.update(day=today, used=0)
        used = st.session_state.get("lookups", 0)
        if used >= LOOKUPS_PER_VISIT or count["used"] >= LOOKUPS_PER_DAY:
            return {**reply, "error": "rate_limited"}
        st.session_state["lookups"] = used + 1
        count["used"] += 1
        model = secret("ANTHROPIC_MODEL", county_rules.DEFAULT_MODEL)
        return {**reply, "result": cached_rules(county, state, model, api_key)}
    except Exception as error:
        print(f"County lookup failed: {type(error).__name__}: {error}")  # shows in the app logs
        return {**reply, "error": "failed"}


GAME_FILE = Path(__file__).resolve().parent / "gigawatt_game.html"
if not GAME_FILE.is_file():
    st.error("gigawatt_game.html is missing. Upload it to the GitHub repository, "
             "in the same place as streamlit_app.py.")
    st.stop()


@st.cache_resource
def game_folder(modified):
    """Streamlit serves a component from a folder, so copy the game into one."""
    folder = Path(tempfile.mkdtemp(prefix="gigawatt_"))
    shutil.copyfile(GAME_FILE, folder / "index.html")
    return str(folder)


game = components.declare_component(
    "gigawatt_county", path=game_folder(GAME_FILE.stat().st_mtime_ns))

api_key = secret("ANTHROPIC_API_KEY")
request = game(lookup_enabled=bool(api_key), answer=st.session_state.get("answer"),
               key="game", default=None)

if api_key and isinstance(request, dict) and request.get("id") != st.session_state.get("last_id"):
    st.session_state["last_id"] = request.get("id")
    st.session_state["answer"] = answer(request, api_key)
    st.rerun()
