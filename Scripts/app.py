import streamlit as st

from components.sidebar import render_sidebar
from components.styles import load_styles
from pages import about, accessibility, clinic_map, data_analysis, home, patient_flow, scenarios


PAGES = {
    "Home": home.render,
    "Clinic Map": clinic_map.render,
    "Accessibility": accessibility.render,
    "Patient Flow": patient_flow.render,
    "Scenario": scenarios.render,
    "Data Analysis": data_analysis.render,
    "About Us": about.render,
}

st.set_page_config(page_title="MEDMAP IRAQ", page_icon="assets/logo.png", layout="wide")
load_styles()
PAGES[render_sidebar()]()
