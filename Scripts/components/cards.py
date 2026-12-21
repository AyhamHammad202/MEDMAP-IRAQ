import pandas as pd
import streamlit as st

from components.sidebar import navigate


FEATURE_CARDS = [
    ("location_on", "Clinic Map", "Interactive Clinic Map", "Find clinics by name or specialty and explore their distribution."),
    ("route", "Accessibility", "Healthcare Accessibility", "Review travel-time zones, coverage areas and supplied routes."),
    ("monitor_heart", "Patient Flow", "Patient Flow Simulation", "Explore simulated arrivals, waiting times and capacity use."),
    ("air", "Data Analysis", "Environmental Insights", "View reported weather, air quality and environmental layers."),
]


def render_feature_cards() -> None:
    for column, (icon, page, title, description) in zip(st.columns(4), FEATURE_CARDS):
        with column, st.container(border=True):
            st.markdown(f":material/{icon}:")
            st.markdown(f"#### {title}")
            st.caption(description)
            st.button(f"Open {page}", on_click=navigate, args=(page,), width="stretch")


def render_metrics(row: pd.Series, fields: dict[str, tuple[str, str]]) -> None:
    metrics = [
        (label, f"{row[field]}{unit}")
        for field, (label, unit) in fields.items()
        if field in row and pd.notna(row[field])
    ]
    if metrics:
        for column, (label, value) in zip(st.columns(len(metrics)), metrics):
            column.metric(label, value, border=True)

