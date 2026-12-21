import folium
import streamlit as st
from streamlit_folium import st_folium

from components.charts import bar_chart
from components.map_components import (
    ACCESSIBILITY_LAYERS,
    ROUTE_COLOR,
    add_accessibility_layers,
    add_geojson_layer,
    add_map_legend,
    baghdad_map,
)
from utils.data_loader import load_csv


def render() -> None:
    st.title("Healthcare Accessibility")
    st.caption("Travel-time, coverage and routing results supplied by the project team.")
    accessibility = load_csv("outputs/accessibility_results.csv")
    routes = load_csv("outputs/routing_results.csv")
    route_map = baghdad_map()
    displayed_layers = add_accessibility_layers(route_map, accessibility)

    if routes is not None and not routes.empty:
        show_routes = st.checkbox("Draw all supplied routes on the map")
        if "clinic_id" in routes:
            clinic_ids = routes["clinic_id"].dropna().astype(str).unique().tolist()
            if clinic_ids:
                selected = st.selectbox("Clinic route", [None, *clinic_ids],
                                        format_func=lambda value: value or "All supplied routes")
                if selected is not None:
                    show_routes = True
                    routes = routes.loc[routes["clinic_id"].astype(str) == selected]
        if show_routes and "route_geometry" in routes and add_geojson_layer(
            route_map, "Supplied routes", routes["route_geometry"].dropna().tolist(), ROUTE_COLOR,
        ):
            displayed_layers["Supplied routes"] = ROUTE_COLOR

    if displayed_layers:
        folium.LayerControl().add_to(route_map)
        add_map_legend(route_map, displayed_layers)
        st_folium(route_map, height=460, use_container_width=True,
                  key="accessibility_map", returned_objects=[])
        st.caption("Available map layers · " + " · ".join(displayed_layers))
    else:
        st.info("Travel-time zones, clinic coverage, underserved areas and route geometry are awaiting team data.")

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
