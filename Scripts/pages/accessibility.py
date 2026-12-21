import streamlit as st

from components.atlas import analytic_map
from components.charts import bar_chart
from components.map_components import ACCESSIBILITY_LAYERS
from utils.data_loader import load_csv


def render() -> None:
    st.title("Healthcare Accessibility")
    st.caption("Explore estimated travel times to the nearest health center across Baghdad.")
    accessibility = load_csv("outputs/accessibility_results.csv")
    routes = load_csv("outputs/routing_results.csv")
    st.markdown('<div class="key"><b>High access</b><b>Moderate access</b><b>Unreachable</b></div>', unsafe_allow_html=True)
    st.iframe(analytic_map("access"), height=510)
    st.caption("Each point represents a population sample. Toggle the approximate simulation boundaries at the top right. Unreachable means no route was found in the model.")

    if accessibility is not None and not accessibility.empty:
        st.subheader("Accessibility results")
        categories = next((field for field in ("area", "zone", "clinic_id") if field in accessibility), None)
        metrics = {
            "travel_time": "Travel time (min)", "coverage_area": "Coverage area",
            "accessibility_score": "Accessibility score",
            "sample_points": "Sample points",
            "estimated_population": "Estimated population",
        }
        available = [field for field in metrics if field in accessibility and accessibility[field].notna().any()]
        if categories and available:
            metric = st.selectbox("Accessibility metric", available, format_func=metrics.get)
            st.plotly_chart(bar_chart(accessibility, categories, metric, metrics[metric]), width="stretch")
        geometry_fields = [field for _, _, field, _ in ACCESSIBILITY_LAYERS]
        table = accessibility.drop(columns=geometry_fields, errors="ignore")
        if len(table.columns):
            st.dataframe(table, hide_index=True, width="stretch")

    if routes is not None and not routes.empty:
        st.subheader("Supplied route information")
        table = routes.drop(columns="route_geometry", errors="ignore")
        if len(table.columns):
            st.dataframe(table, hide_index=True, width="stretch")
        if {"clinic_id", "travel_time"}.issubset(routes.columns) and routes["travel_time"].notna().any():
            st.plotly_chart(bar_chart(routes, "clinic_id", "travel_time", "Route travel time (min)"),
                            width="stretch")
