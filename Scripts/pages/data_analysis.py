import streamlit as st

from components.charts import bar_chart
from pages import environment
from utils.data_loader import load_csv


SQL_DIR = "../Data/Processed/SQL_Analysis"


def _render_distribution(path: str, category: str, title: str, top: int | None = None) -> None:
    frame = load_csv(f"{SQL_DIR}/{path}")
    if frame is None or frame.empty or category not in frame or "total_centers" not in frame:
        st.info(f"{title} is awaiting {path}.")
        return
    frame = frame.dropna(subset=[category]).sort_values("total_centers", ascending=False)
    if top:
        frame = frame.head(top)
    st.plotly_chart(bar_chart(frame, category, "total_centers", title), width="stretch")


def _render_centers() -> None:
    by_district, by_specialty = st.columns(2)
    with by_district:
        _render_distribution("centers_by_district.csv", "district", "Centers by district")
    with by_specialty:
        _render_distribution("centers_by_specialty.csv", "specialty", "Centers by specialty (top 12)", top=12)


def render() -> None:
    st.title("Data Analysis")
    st.caption("Clinic distribution and environmental conditions drawn from the project datasets.")
    centers, environment_tab = st.tabs([":material/bar_chart: Clinic distribution",
                                        ":material/air: Environment"])
    with centers:
        _render_centers()
    with environment_tab:
        environment.render()
