from html import escape
import streamlit as st


def heading(section, title, description):
    st.html(f"""<header class="page-intro">
    <span>{escape(section)}</span><h1>{escape(title)}</h1>
    <p>{escape(description)}</p></header>""")


def open_district(name):
    from components.sidebar import navigate
    st.session_state.map_search = ("district", name)
    navigate("Clinic Map")
