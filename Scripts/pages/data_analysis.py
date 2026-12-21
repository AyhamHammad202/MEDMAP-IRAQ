import streamlit as st

from components.charts import grouped_bar
from pages import environment
from utils.data_loader import load_csv, load_display_clinics
from components.layout import heading, open_district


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


def _compare():
    clinics = load_display_clinics()
    districts = clinics.district.value_counts().index.tolist()
    if len(districts) < 2:
        st.info("Two districts are needed for comparison.")
        return
    left, right = st.columns(2)
    first = left.selectbox("First district", districts)
    second = right.selectbox("Compare with", [d for d in districts if d != first])
    for col, name in [(left,first),(right,second)]:
        rows = clinics[clinics.district == name]
        known = rows[rows.specialty != "Other"]
        with col, st.container(border=True):
            st.html(f'<div class="compare-line">Clinics <b>{len(rows):,}</b></div>'
                    f'<div class="compare-line">Specialties <b>{known.specialty.nunique()}</b></div>'
                    f'<div class="compare-line">Specialty unknown <b>{len(rows)-len(known)}</b></div>')
            st.button(f"Map · {name}", icon=":material/map:", on_click=open_district, args=(name,), width="stretch")
    counts = clinics[clinics.specialty != "Other"].groupby(["specialty","district"]).size().unstack(fill_value=0)
    view = counts.reindex(columns=[first,second],fill_value=0)
    view = view.loc[view.sum(axis=1).sort_values(ascending=False).loc[lambda x:x>0].index]
    st.subheader("Recorded specialties")
    st.caption("Counts show listed clinics. Missing specialty records are excluded from this table.")
    st.dataframe(view.rename_axis("Specialty"),width="stretch")


def render():
    heading("Baghdad", "Districts & weather", "Compare clinics across two districts, browse citywide totals or view archived observations.")
    view = st.segmented_control("View", ["Compare districts","All districts","Weather & air"],default="Compare districts",label_visibility="collapsed")
    if view == "Weather & air":
        environment.render()
    elif view == "All districts":
        _render_centers()
    else:
        _compare()
