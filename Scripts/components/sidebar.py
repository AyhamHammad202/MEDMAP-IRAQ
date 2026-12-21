import base64
from functools import lru_cache
from pathlib import Path

import streamlit as st


# (page key, material icon)
NAV_ITEMS = [
    ("Home", "home"),
    ("Clinic Map", "location_on"),
    ("Accessibility", "accessible"),
    ("Patient Flow", "groups"),
    ("Scenario", "bar_chart"),
    ("Data Analysis", "analytics"),
    ("About Us", "info"),
]
PAGES = [name for name, _ in NAV_ITEMS]
LOGO_PATH = Path(__file__).resolve().parent.parent / "assets" / "logo.png"


def navigate(page: str) -> None:
    if page != "Clinic Map":
        st.session_state.pop("map_search", None)
    st.session_state.page = page


@lru_cache(maxsize=1)
def _logo_data_uri() -> str:
    return "data:image/png;base64," + base64.b64encode(LOGO_PATH.read_bytes()).decode()


def render_sidebar() -> str:
    """Draw the left sidebar and return the active page name."""
    if st.session_state.get("page") not in PAGES:
        st.session_state.page = PAGES[0]
    current = st.session_state.page

    with st.sidebar:
        st.markdown(
            f"""
            <div class="brand">
                <img src="{_logo_data_uri()}" alt="MEDMAP IRAQ logo">
                <p class="brand-title">MEDMAP IRAQ</p>
                <p class="brand-subtitle">Baghdad • Health Atlas</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        with st.container(key="sidenav"):
            for name, icon in NAV_ITEMS:
                st.button(
                    name,
                    key=f"nav_{name.replace(' ', '_').lower()}",
                    icon=f":material/{icon}:",
                    type="primary" if name == current else "secondary",
                    on_click=navigate,
                    args=(name,),
                    width="stretch",
                )
        st.markdown(
            """
            <div class="sidebar-footer">
                <strong>University of Baghdad</strong><br>
                College of Excellence<br>
                Applied Information Systems
            </div>
            """,
            unsafe_allow_html=True,
        )
    with st.container(key="quicknav"):
        st.selectbox("Navigate", PAGES, index=PAGES.index(current), key="jump_" + current,
                     label_visibility="collapsed", on_change=_jump, args=(current,))
    return current


def _jump(current):
    navigate(st.session_state["jump_" + current])
