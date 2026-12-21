import streamlit as st

from components.cards import render_metrics
from components.charts import bar_chart, line_chart
from utils.data_loader import load_csv


FIELDS = {
    "simulated_arrivals": ("Patient arrivals", ""),
    "simulated_completions": ("Patients completing service", ""),
    "simulated_waiting_time": ("Waiting time", " min"),
    "clinic_capacity": ("Clinic capacity", ""),
    "capacity_utilization": ("Capacity utilization", "%"),
}


def render() -> None:
    st.title("Patient Flow")
    st.caption("Simulated results supplied by Student 3.")
    frame = load_csv("outputs/simulation_results.csv")
    if frame is None or frame.empty:
        st.info("Patient-flow results are awaiting outputs/simulation_results.csv.")
        return

    st.warning("SIMULATED RESULTS · Patient activity, waiting times and capacity reflect the supplied simulation.")
    if "test" in frame:
        tests = frame["test"].dropna().unique().tolist()
        if tests:
            test = st.selectbox("Simulation test", tests)
            frame = frame.loc[frame["test"] == test]
    if "clinic_id" in frame:
        clinic_ids = frame["clinic_id"].dropna().astype(str).unique().tolist()
        if clinic_ids:
            clinic = st.selectbox("Clinic", [None, *clinic_ids],
                                  format_func=lambda value: value or "All clinics")
            if clinic is not None:
                frame = frame.loc[frame["clinic_id"].astype(str) == clinic]

    st.subheader("Reported patient flow")
    snapshot = frame.iloc[-1]
    details = [str(snapshot[field]) for field in ("clinic_id", "time")
               if field in snapshot and snapshot.notna()[field]]
    st.caption("Last reported record" + (" · " + " · ".join(details) if details else ""))
    render_metrics(snapshot, FIELDS)

    time_field = next((field for field in ("time", "date") if field in frame), None)
    chart_fields = [field for field in FIELDS if field in frame and frame[field].notna().any()]
    columns = st.columns(2)
    for index, field in enumerate(chart_fields):
        label, unit = FIELDS[field]
        title = f"{label} ({unit.strip()})" if unit else label
        if time_field:
            figure = line_chart(frame, time_field, field, title, group="clinic_id" if "clinic_id" in frame else None)
        else:
            display = frame if "clinic_id" in frame else frame.assign(record=range(1, len(frame) + 1))
            figure = bar_chart(display, "clinic_id" if "clinic_id" in frame else "record", field, title)
        columns[index % 2].plotly_chart(figure, width="stretch")
    if "capacity_utilization" not in chart_fields:
        st.caption("Capacity utilization is awaiting a reported value from Student 3.")

    st.subheader("Simulation results")
    st.dataframe(frame, hide_index=True, width="stretch")
