import streamlit as st

from components.charts import grouped_bar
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
    st.subheader(title, anchor=False)
    frame = frame.iloc[::-1].copy()
    frame["label"] = frame[category].astype(str).map(lambda value: value if len(value)<21 else value[:19]+"…")
    fig = grouped_bar(frame, "label", {"total_centers":"Clinics"}, "", horizontal=True)
    fig.update_traces(text=frame.total_centers, textposition="outside", cliponaxis=False,customdata=frame[category],
                      hovertemplate="%{customdata} · %{x}<extra></extra>")
    fig.update_layout(showlegend=False, height=510, margin=dict(l=8,r=36,t=10,b=12),
                      yaxis=dict(automargin=True),xaxis=dict(visible=False))
    st.plotly_chart(fig,width="stretch",theme=None)


def _render_centers() -> None:
    by_district, by_specialty = st.columns(2)
    with by_district:
        _render_distribution("centers_by_district.csv", "district", "Centers by district")
    with by_specialty:
        _render_distribution("centers_by_specialty.csv", "specialty", "Top 12 specialties", top=12)


def render() -> None:
    st.title("Data Analysis")
    st.caption("Clinic distribution and environmental conditions drawn from the project datasets.")
    centers, environment_tab = st.tabs([":material/bar_chart: Clinic distribution",
                                        ":material/air: Environment"])
    with centers:
        _render_centers()
    with environment_tab:
        environment.render()
