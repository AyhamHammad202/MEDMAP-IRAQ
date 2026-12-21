import streamlit as st

from components.atlas import analytic_map
from components.charts import bar_chart
from components.map_components import ACCESSIBILITY_LAYERS
from utils.data_loader import load_csv


def render() -> None:
    from components.layout import heading
    heading("Road network", "Travel times", "Select a point to see its estimated travel time and population. Turn scenario boundaries on or off in the map.")
    accessibility = load_csv("outputs/accessibility_results.csv")
    routes = load_csv("outputs/routing_results.csv")
    if accessibility is not None and not accessibility.empty:
        counts = accessibility.groupby("zone").sample_points.sum()
        levels = [("High Accessibility","Up to 15 min"), ("Moderate Accessibility","Over 15 to 30 min"), ("Unreachable","No route")]
        st.html('<div class="key">' + "".join(f'<b>{label} · {counts.get(zone,0):,}</b>' for zone,label in levels) + '</div>')
    selected = st.segmented_control("Show points", ["All","High access","Moderate access","No route"], format_func=lambda v: {"High access":"≤ 15 min","Moderate access":"15–30 min"}.get(v,v), default="All",label_visibility="collapsed")
    st.iframe(analytic_map("access", selected or "All"), height=510)
    st.caption("Counts refer to sampled locations. The model found no road connection for points marked “No route”. The summary below includes every point.")

    if accessibility is not None and not accessibility.empty:
        st.subheader("Citywide summary")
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
        table = accessibility.drop(columns=geometry_fields, errors="ignore").copy()
        if "estimated_population" in table:
            table["estimated_population"] = table.estimated_population.round().astype("Int64")
        table.rename(columns={"zone":"Access level","estimated_population":"Estimated residents","sample_points":"Sample points"}, inplace=True)
        if len(table.columns):
            st.dataframe(table, hide_index=True, width="stretch")

    if routes is not None and not routes.empty:
        st.subheader("Travel time by clinic")
        run = st.selectbox("Travel scenario", routes.test.unique(), format_func=lambda v:v.replace("_"," ").title())
        view = routes.loc[routes.test == run].sort_values("travel_time")
        table = view[["name","district","travel_time","distance_km","routing_method"]].copy()
        table.columns = ["Clinic","District","Travel (min)","Distance (km)","Method"]
        st.caption("Routes start at the simulation origin. Times are estimates for the selected scenario.")
        st.dataframe(table, hide_index=True, width="stretch")
