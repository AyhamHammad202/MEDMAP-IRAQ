import pandas as pd
import streamlit as st

from components.charts import COLORS, grouped_bar
from utils.configuration import (
    HIGH_ACCESS_MINUTES,
    LONG_WAIT_MINUTES,
    POPULATION_POINTS_PATH,
    WAIT_CAP_MINUTES,
)
from utils.data_loader import CLINIC_DATA_PATH, file_stamp, load_clinics, load_csv
from utils.scenario_engine import PRESETS, Assumptions, ScenarioInputs, ScenarioResult, build_context, simulate

BASELINE = ScenarioInputs(name="Baseline")
UTILIZATION_BANDS = [("Under 60%", 0, 60), ("60-85%", 60, 85), ("85-100%", 85, 100), ("Overloaded", 100, float("inf"))]


@st.cache_resource(show_spinner="Preparing the scenario model...")
def _context(clinic_stamp: float, grid_stamp: float):
    return build_context(load_clinics(), load_csv(POPULATION_POINTS_PATH))


@st.cache_data(show_spinner=False)
def _run(inputs: ScenarioInputs, assumptions: Assumptions, clinic_stamp: float, grid_stamp: float) -> ScenarioResult:
    return simulate(_context(clinic_stamp, grid_stamp), inputs, assumptions)


def _apply_preset() -> None:
    preset = st.session_state.get("sc_preset")
    if preset in PRESETS:
        st.session_state.sc_demand, st.session_state.sc_speed = PRESETS[preset]


def _match_preset() -> None:
    values = (round(st.session_state.sc_demand, 2), round(st.session_state.sc_speed, 2))
    st.session_state.sc_preset = next((name for name, preset in PRESETS.items() if preset == values), "Custom")


def _reset():
    for key in list(st.session_state):
        if key.startswith("sc_") or key == "scenario_results_view":
            del st.session_state[key]


def _controls(districts: list[str]) -> tuple[ScenarioInputs, Assumptions]:
    st.session_state.setdefault("sc_demand", 1.0)
    st.session_state.setdefault("sc_speed", 1.0)
    st.session_state.setdefault("sc_preset", "Normal Day")
    with st.container(border=True):
        title, reset = st.columns([3,1],vertical_alignment="center")
        title.markdown("##### Choose a scenario")
        reset.button("Reset",icon=":material/restart_alt:",on_click=_reset,width="stretch")
        st.segmented_control("Preset", [*PRESETS, "Custom"], key="sc_preset", on_change=_apply_preset,
                             selection_mode="single", label_visibility="collapsed")
        demand_col, speed_col = st.columns(2)
        demand_col.slider("Patient demand (× a normal day)", 0.5, 3.0, step=0.05, key="sc_demand",
                          on_change=_match_preset, help="1.0 is the normal level of clinic visits.")
        speed_col.slider("Travel speed (× normal traffic)", 0.4, 1.2, step=0.05, key="sc_speed",
                         on_change=_match_preset, help="Below 1.0 means slower traffic, for example during a dust storm.")
    with st.expander("Clinic closures and extra clinics"):
        closure_col, relief_col = st.columns(2)
        with closure_col:
            closed = st.multiselect("Close clinics in districts", districts, key="sc_closed", placeholder="No closures",
                                    help="The busiest clinics in each district close first.")
            percent = st.slider("Share of clinics closed in those districts (%)", 0, 100, 25, step=5,
                                key="sc_percent", disabled=not closed)
        with relief_col:
            relief_district = st.selectbox("Add relief clinics in", [None, *districts], key="sc_relief",
                                           format_func=lambda value: value or "No new clinics",
                                           help="New clinics open beside the busiest clinics of the district.")
            relief_count = st.number_input("Number of relief clinics", 0, 100, 10, key="sc_count", disabled=relief_district is None)
    with st.expander("Model assumptions"):
        st.caption("Capacity and visit rates are not measured for any clinic. These are planning assumptions; "
                   "change them to see how sensitive the results are.")
        first, second, third, fourth = st.columns(4)
        visits = first.number_input("Visits per person a year", 0.5, 10.0, Assumptions.visits_per_person_year, 0.5, key="sc_visits")
        servers = second.number_input("Staff stations per clinic", 1, 12, Assumptions.servers_per_clinic, key="sc_servers")
        minutes = third.number_input("Minutes per visit", 5.0, 60.0, Assumptions.service_minutes, 5.0, key="sc_minutes")
        hours = fourth.number_input("Opening hours a day", 4.0, 16.0, Assumptions.operating_hours, 1.0, key="sc_hours")
    preset = st.session_state.sc_preset
    inputs = ScenarioInputs(
        name=preset if preset in PRESETS or preset == "Custom" else "Custom",
        demand_multiplier=float(st.session_state.sc_demand), speed_factor=float(st.session_state.sc_speed),
        closed_districts=tuple(closed), closure_percent=int(percent) if closed else 0,
        relief_district=relief_district, relief_clinics=int(relief_count) if relief_district else 0,
    )
    return inputs, Assumptions(float(visits), int(servers), float(minutes), float(hours))


def _delta(value: float, base: float, unit: str = "", decimals: int = 1) -> str | None:
    change = value - base
    return None if abs(change) < 10 ** -decimals / 2 else f"{change:+,.{decimals}f}{unit}"


def _metrics(result: ScenarioResult, base: ScenarioResult) -> None:
    k, b = result.kpis, base.kpis
    first = st.columns(4)
    first[0].metric("Daily clinic visits", f"{k['daily_visits']:,.0f}", _delta(k["daily_visits"], b["daily_visits"], decimals=0),
                    delta_color="off", border=True)
    first[1].metric("System utilization", f"{k['utilization']:.0f}%", _delta(k["utilization"], b["utilization"], " pp", 0),
                    delta_color="inverse", border=True, help="Visits compared with the capacity of all open clinics.")
    first[2].metric("Overloaded clinics", f"{k['overloaded_clinics']:,}", _delta(k["overloaded_clinics"], b["overloaded_clinics"], decimals=0),
                    delta_color="inverse", border=True, help="Clinics whose demand reaches or exceeds their capacity.")
    first[3].metric("Long-wait visits", f"{k['long_wait_visit_share']:.0f}%",
                    _delta(k["long_wait_visit_share"], b["long_wait_visit_share"], " pp", 0), delta_color="inverse", border=True,
                    help=f"Share of visits at clinics with a mean wait over {LONG_WAIT_MINUTES} min or beyond capacity.")
    second = st.columns(4)
    second[0].metric("Average wait", f"{k['avg_wait']:.0f} min", _delta(k["avg_wait"], b["avg_wait"], " min", 0),
                     delta_color="inverse", border=True,
                     help=f"Clinics beyond capacity are scored at {WAIT_CAP_MINUTES} min, so this is an index for comparing scenarios.")
    second[1].metric("Average travel time", f"{k['avg_travel']:.1f} min", _delta(k["avg_travel"], b["avg_travel"], " min"),
                     delta_color="inverse", border=True)
    second[2].metric("Average visit time", f"{k['avg_total']:.0f} min", _delta(k["avg_total"], b["avg_total"], " min", 0),
                     delta_color="inverse", border=True, help="Travel plus wait.")
    second[3].metric(f"Residents within {HIGH_ACCESS_MINUTES} min", f"{k['high_access_share']:.1f}%",
                     _delta(k["high_access_share"], b["high_access_share"], " pp"), border=True,
                     help="Share of Baghdad's residents who can reach an open clinic within this time.")


def _status(k: dict[str, float]) -> tuple[str, str]:
    if k["utilization"] >= 100 or k["long_wait_visit_share"] >= 70:
        return "Critical", "error"
    if k["utilization"] >= 75 or k["long_wait_visit_share"] >= 45:
        return "Strained", "warning"
    return "Stable", "success"


def _insights(result: ScenarioResult, base: ScenarioResult) -> list[str]:
    k, b = result.kpis, base.kpis
    lines = []
    if k["overloaded_clinics"] != b["overloaded_clinics"]:
        lines.append(f"Overloaded clinics move from {b['overloaded_clinics']:,} to {k['overloaded_clinics']:,} "
                     f"({k['overloaded_share']:.0f}% of open clinics).")
    if abs(k["avg_travel"] - b["avg_travel"]) >= 0.1:
        lines.append(f"Average travel time changes from {b['avg_travel']:.1f} to {k['avg_travel']:.1f} minutes.")
    if abs(k["high_access_share"] - b["high_access_share"]) >= 0.1:
        lines.append(f"Residents within {HIGH_ACCESS_MINUTES} minutes of a clinic change from "
                     f"{b['high_access_share']:.1f}% to {k['high_access_share']:.1f}%.")
    worst = result.districts.sort_values(["long_wait_visit_share", "wait_min"], ascending=False).head(3)
    lines.append("Most strained districts: " + ", ".join(
        f"{row.district} ({row.long_wait_visit_share:.0f}% of visits at long-wait clinics)" for row in worst.itertuples()) + ".")
    if k["unserved_per_day"] > 0:
        lines.append(f"About {k['unserved_per_day']:,.0f} visits a day exceed clinic capacity.")
    lines.extend(result.notes)
    return lines


def _overview_tab(result: ScenarioResult, base: ScenarioResult) -> None:
    left, right = st.columns(2)
    frame = pd.DataFrame({
        "measure": ["Average wait", "Average travel", "Average visit time"],
        "baseline": [base.kpis["avg_wait"], base.kpis["avg_travel"], base.kpis["avg_total"]],
        "scenario": [result.kpis["avg_wait"], result.kpis["avg_travel"], result.kpis["avg_total"]],
    })
    left.plotly_chart(grouped_bar(frame, "measure", {"baseline": "Baseline", "scenario": "This scenario"},
                                  "Time per visit (minutes)"), width="stretch")
    bands = pd.DataFrame({"band": list(base.access_bands), "baseline": list(base.access_bands.values()),
                          "scenario": list(result.access_bands.values())})
    right.plotly_chart(grouped_bar(bands, "band", {"baseline": "Baseline", "scenario": "This scenario"},
                                   "Residents by travel time to a clinic (%)"), width="stretch")


def _district_tab(result: ScenarioResult, base: ScenarioResult) -> None:
    merged = result.districts.merge(
        base.districts[["district", "wait_min", "travel_min", "total_min"]].rename(
            columns={"wait_min": "base_wait", "travel_min": "base_travel", "total_min": "base_total"}),
        on="district", how="left").sort_values("total_min", ascending=False)
    st.plotly_chart(grouped_bar(merged, "district", {"base_total": "Baseline", "total_min": "This scenario"},
                                "Average visit time by district (minutes)"), width="stretch")
    table = merged[["district", "clinics", "daily_visits", "utilization", "wait_min", "travel_min", "total_min",
                    "base_total", "overloaded", "long_wait_visit_share"]].assign(change=lambda f: f["total_min"] - f["base_total"])
    st.dataframe(
        table.drop(columns="base_total"), hide_index=True, width="stretch",
        column_config={
            "district": "District", "clinics": st.column_config.NumberColumn("Open clinics", format="%d"),
            "daily_visits": st.column_config.NumberColumn("Daily visits", format="%,.0f"),
            "utilization": st.column_config.ProgressColumn("Utilization %", min_value=0, max_value=200, format="%.0f%%"),
            "wait_min": st.column_config.NumberColumn("Wait (min)", format="%.0f"),
            "travel_min": st.column_config.NumberColumn("Travel (min)", format="%.1f"),
            "total_min": st.column_config.NumberColumn("Visit time (min)", format="%.0f"),
            "overloaded": st.column_config.NumberColumn("Overloaded clinics", format="%d"),
            "long_wait_visit_share": st.column_config.NumberColumn("Long-wait visits %", format="%.0f"),
            "change": st.column_config.NumberColumn("Change vs baseline (min)", format="%+.1f"),
        },
    )


def _band_counts(result: ScenarioResult) -> list[int]:
    live = result.clinics.loc[result.clinics["open"], "utilization"]
    return [int(((live >= low) & (live < high)).sum()) for _, low, high in UTILIZATION_BANDS]


def _clinic_tab(result: ScenarioResult, base: ScenarioResult) -> None:
    bands = pd.DataFrame({"band": [name for name, _, _ in UTILIZATION_BANDS],
                          "baseline": _band_counts(base), "scenario": _band_counts(result)})
    left, right = st.columns([2, 3])
    left.plotly_chart(grouped_bar(bands, "band", {"baseline": "Baseline", "scenario": "This scenario"},
                                  "Clinics by utilization"), width="stretch")
    busiest = result.clinics.loc[result.clinics["open"]].merge(
        base.clinics[["clinic_id", "utilization"]].rename(columns={"utilization": "base_utilization"}), on="clinic_id")
    busiest = busiest.sort_values("utilization", ascending=False).head(15)
    right.markdown("##### Busiest clinics in this scenario")
    right.dataframe(
        busiest[["name", "district", "daily_visits", "utilization", "base_utilization", "wait_min"]],
        hide_index=True, width="stretch", height=420,
        column_config={
            "name": "Clinic", "district": "District",
            "daily_visits": st.column_config.NumberColumn("Daily visits", format="%,.0f"),
            "utilization": st.column_config.NumberColumn("Utilization %", format="%.0f"),
            "base_utilization": st.column_config.NumberColumn("Baseline %", format="%.0f"),
            "wait_min": st.column_config.NumberColumn("Wait (min)", format="%.0f",
                                                      help=f"{WAIT_CAP_MINUTES} means the clinic cannot keep up."),
        },
    )


def _compare_tab(current: ScenarioInputs, assumptions: Assumptions, stamps: tuple[float, float]) -> None:
    runs = {name: _run(ScenarioInputs(name, demand, speed), assumptions, *stamps) for name, (demand, speed) in PRESETS.items()}
    if current.name == "Custom" or current.closure_percent or current.relief_clinics:
        runs["Your scenario"] = _run(current, assumptions, *stamps)
    rows = {
        "Daily visits": ("daily_visits", "{:,.0f}"), "System utilization (%)": ("utilization", "{:.0f}"),
        "Overloaded clinics": ("overloaded_clinics", "{:,.0f}"), "Long-wait visits (%)": ("long_wait_visit_share", "{:.0f}"),
        "Average wait (min)": ("avg_wait", "{:.0f}"), "Average travel (min)": ("avg_travel", "{:.1f}"),
        "Average visit time (min)": ("avg_total", "{:.0f}"), f"Residents within {HIGH_ACCESS_MINUTES} min (%)": ("high_access_share", "{:.1f}"),
        f"Residents over 30 min (%)": ("poor_access_share", "{:.1f}"), "Visits above capacity a day": ("unserved_per_day", "{:,.0f}"),
    }
    table = pd.DataFrame({label: [fmt.format(result.kpis[key]) for key, fmt in rows.values()] for label, result in runs.items()},
                         index=list(rows))
    st.dataframe(table, width="stretch")
    chart = pd.DataFrame({"scenario": list(runs), "utilization": [r.kpis["utilization"] for r in runs.values()],
                          "long_wait": [r.kpis["long_wait_visit_share"] for r in runs.values()]})
    st.plotly_chart(grouped_bar(chart, "scenario", {"utilization": "System utilization (%)",
                                                    "long_wait": "Long-wait visits (%)"},
                                "How each scenario strains the system"), width="stretch")


def _recorded_runs() -> None:
    recorded = load_csv("outputs/scenario_results.csv")
    st.info("These are single-clinic simulations supplied by Student 3. Each scenario row was run on a different "
            "clinic, so its waiting times cannot be compared across rows. The scenario lab above applies every "
            "scenario to all clinics, which is why it is used for comparisons.")
    if recorded is None or recorded.empty:
        st.caption("No recorded runs are available.")
        return
    st.dataframe(recorded, hide_index=True, width="stretch")


def render() -> None:
    from components.layout import heading
    heading("Simulation", "Scenario planner", "Choose a preset or adjust the sliders. Results update as you make changes.")
    try:
        clinics = load_clinics()
    except ValueError as error:
        st.error(str(error))
        return
    if clinics.empty or load_csv(POPULATION_POINTS_PATH) is None:
        st.info("The scenario model needs the clinic inventory and the population accessibility grid.")
        return
    districts = sorted(clinics["district"].dropna().astype(str).unique())
    inputs, assumptions = _controls(districts)
    stamps = (file_stamp(CLINIC_DATA_PATH), file_stamp(POPULATION_POINTS_PATH))
    try:
        result = _run(inputs, assumptions, *stamps)
    except ValueError as error:
        st.error(f"{error} Reduce the closures to see results.")
        return
    base = _run(BASELINE, assumptions, *stamps)

    st.caption("Changes compare this model with a normal day. “pp” means percentage points.")
    status, kind = _status(result.kpis)
    getattr(st, kind)(f"**System status: {status}** · {inputs.name} · "
                      f"{result.kpis['open_clinics']:,} open clinics"
                      + (f" · {result.closed_count} closed" if result.closed_count else "")
                      + (f" · {result.added_count} relief clinics added" if result.added_count else ""))
    minutes = result.kpis["avg_total"]
    change = minutes - base.kpis["avg_total"]
    comparison = ("About the same as a normal day" if abs(change) < 0.05
                  else f"{abs(change):.1f} min {'longer' if change > 0 else 'shorter'} than a normal day")
    st.html(f"""<div class="story"><strong>{minutes:.1f} min for travel and waiting</strong>
    <p>{comparison}. This estimate combines {result.kpis['avg_travel']:.1f} min of travel
    and {result.kpis['avg_wait']:.1f} min of waiting, before treatment.</p></div>""")
    with st.container(key="kpis"):
        _metrics(result, base)
    with st.container(border=True):
        st.markdown("##### What this scenario means")
        for line in _insights(result, base):
            st.markdown(f"- {line}")

    view = st.radio(
        "Scenario results", ["Impact overview", "Districts", "Clinics", "Compare scenarios", "Recorded runs"],
        horizontal=True, key="scenario_results_view",
    )
    if view == "Impact overview":
        _overview_tab(result, base)
    elif view == "Districts":
        _district_tab(result, base)
    elif view == "Clinics":
        _clinic_tab(result, base)
    elif view == "Compare scenarios":
        _compare_tab(inputs, assumptions, stamps)
    else:
        _recorded_runs()
