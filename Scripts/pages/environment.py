from components.atlas import analytic_map
import pandas as pd
import streamlit as st


from components.cards import render_metrics
from components.charts import line_chart

from utils.data_loader import load_csv


WEATHER = {
    "temperature": ("Temperature", " °C"),
    "wind_speed": ("Wind speed", " km/h"),
    "humidity": ("Relative humidity", "%"),
    "weather_condition": ("Conditions", ""),
}
AIR_QUALITY = {
    "air_quality_value": ("Air quality (reported index)", ""),
    "pm2_5": ("PM2.5", " µg/m³"),
    "pm10": ("PM10", " µg/m³"),
}


def _render_observations(title: str, path: str, fields: dict[str, tuple[str, str]]) -> None:
    st.subheader(title)
    frame = load_csv(path)
    if frame is None or frame.empty:
        st.info(f"{title} observations are awaiting {path}.")
        return
    date_field = next((field for field in ("date", "time") if field in frame), None)
    snapshot = frame.iloc[-1]
    recorded = snapshot.get(date_field) if date_field is not None else None
    st.caption(f"Last reported record · {recorded}" if pd.notna(recorded) else "Last reported record")
    render_metrics(snapshot, fields)

    available = [field for field in fields if field != "weather_condition"
                 and field in frame and frame[field].notna().any()]
    if date_field and available:
        metric = st.selectbox(
            f"{title} chart metric", available, format_func=lambda field: fields[field][0],
        )
        label, unit = fields[metric]
        chart_title = f"{label} ({unit.strip()})" if unit else label
        st.plotly_chart(line_chart(frame, date_field, metric, chart_title), width="stretch")
    with st.expander(f"{title} observations"):
        st.dataframe(frame, hide_index=True, width="stretch")


@st.fragment(run_every="5m")
def render() -> None:
    st.subheader("Environment")
    st.caption("Archived measurements from two observation points in Baghdad.")
    st.button("Reload supplied observations", help="Read the latest weather and air-quality files from the project.")
    st.iframe(analytic_map("environment"), height=370)
    weather, air_quality = st.columns(2)
    with weather:
        _render_observations("Weather", "data/weather.csv", WEATHER)
    with air_quality:
        _render_observations("Air quality", "data/air_quality.csv", AIR_QUALITY)

