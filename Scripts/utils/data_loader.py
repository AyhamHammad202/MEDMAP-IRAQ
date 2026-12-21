import json
from ast import literal_eval
from pathlib import Path

import pandas as pd
import streamlit as st


PROJECT_ROOT = Path(__file__).resolve().parent.parent
CLINIC_DATA_PATH = "data/clinics_clean.json"

STUDENT_RESULTS = "../Data/Processed/Student3_Results"
SIMULATION_FIELDS = {
    "sim_wait_time_min": "simulated_waiting_time",
    "patients_arrived_simulated": "simulated_arrivals",
    "patients_completed_simulated": "simulated_completions",
}
TEAM_CSV = {
    "outputs/accessibility_results.csv": (
        "../Data/Processed/Accessibility/accessibility_summary.csv",
        {"accessibility_level": "zone"},
    ),
    "outputs/routing_results.csv": (
        f"{STUDENT_RESULTS}/student3_candidate_results.csv", {"travel_time_min": "travel_time"},
    ),
    "outputs/simulation_results.csv": (
        f"{STUDENT_RESULTS}/student3_candidate_results.csv", SIMULATION_FIELDS,
    ),
    "outputs/scenario_results.csv": (
        f"{STUDENT_RESULTS}/scenario_results.csv", {**SIMULATION_FIELDS, "travel_time_min": "travel_time"},
    ),
    "data/weather.csv": (
        "../Data/Weather/weather.csv",
        {"temperature_2m": "temperature", "relative_humidity_2m": "humidity", "wind_speed_10m": "wind_speed"},
    ),
    "data/air_quality.csv": (
        "../Data/Weather/air_quality.csv", {"european_aqi": "air_quality_value"},
    ),
}

CLINIC_COLUMNS = [
    "clinic_id",
    "name",
    "lat",
    "lon",
    "specialty",
    "district",
    "capacity",
    "address",
    "is_demonstration",
]


def load_clinics() -> pd.DataFrame:
    """Read clinic records from JSON and adapt them to the dashboard schema."""
    path = PROJECT_ROOT / CLINIC_DATA_PATH
    try:
        return _read_clinics(path, path.stat().st_mtime_ns)
    except FileNotFoundError:
        return pd.DataFrame(columns=CLINIC_COLUMNS)
    except OSError as error:
        raise ValueError(f"Unable to read clinic data at {path}: {error}") from error


@st.cache_data(show_spinner=False, max_entries=12)
def _read_clinics(path: Path, modified_ns: int) -> pd.DataFrame:
    try:
        records = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        return pd.DataFrame(columns=CLINIC_COLUMNS)
    except (OSError, ValueError) as error:
        raise ValueError(f"Unable to read clinic data at {path}: {error}") from error
    if not isinstance(records, list) or not all(isinstance(row, dict) for row in records):
        raise ValueError(f"{CLINIC_DATA_PATH} must contain a JSON array of clinic objects.")
    if not records:
        return pd.DataFrame(columns=CLINIC_COLUMNS)
    clinics = pd.DataFrame.from_records(records)

    aliases = {
        "clinic_id": ("clinic_id", "id"),
        "name": ("name", "clinic_name"),
        "lat": ("lat", "latitude"),
        "lon": ("lon", "longitude"),
    }
    for column, candidates in aliases.items():
        if column not in clinics:
            source = next((candidate for candidate in candidates if candidate in clinics), None)
            clinics[column] = clinics[source] if source else pd.NA

    for column in ("specialty", "district", "capacity", "address", "is_demonstration"):
        if column not in clinics:
            clinics[column] = pd.NA

    clinics["clinic_id"] = clinics["clinic_id"].fillna("").astype(str).str.strip()
    empty_ids = clinics["clinic_id"].eq("")
    clinics.loc[empty_ids, "clinic_id"] = [
        f"clinic-{index + 1}" for index in clinics.index[empty_ids]
    ]
    clinics["name"] = clinics["name"].fillna("").astype(str).str.strip()
    empty_names = clinics["name"].eq("")
    clinics.loc[empty_names, "name"] = "Unnamed clinic"
    for column, fallback in (
        ("specialty", "Other"),
        ("district", "Unknown district"),
        ("address", "Address unavailable"),
    ):
        clinics[column] = clinics[column].fillna("").astype(str).str.strip()
        clinics.loc[clinics[column].eq(""), column] = fallback

    clinics["lat"] = pd.to_numeric(clinics["lat"], errors="coerce")
    clinics["lon"] = pd.to_numeric(clinics["lon"], errors="coerce")
    clinics["capacity"] = pd.to_numeric(clinics["capacity"], errors="coerce")
    clinics["is_demonstration"] = clinics["is_demonstration"].map(
        lambda value: str(value).strip().lower() in {"true", "1", "yes"}
    )
    return clinics[CLINIC_COLUMNS].reset_index(drop=True)


def get_clinics_with_scenario_additions() -> pd.DataFrame:
    """Combine source clinics with rows added in the current Streamlit session."""
    clinics = load_clinics()
    try:
        import streamlit as st

        additions = st.session_state.get("added_clinics", [])
    except (ImportError, RuntimeError):
        additions = []

    if additions:
        clinics = pd.concat(
            [clinics, pd.DataFrame(additions).reindex(columns=CLINIC_COLUMNS)],
            ignore_index=True,
        )
    return clinics


def load_csv(relative_path: str) -> pd.DataFrame | None:
    """Load an optional project CSV, returning None when it is unavailable."""
    path = PROJECT_ROOT / relative_path
    aliases = {}
    if not path.exists() and relative_path in TEAM_CSV:
        team_path, aliases = TEAM_CSV[relative_path]
        path = PROJECT_ROOT / team_path
    try:
        return _read_csv(path, path.stat().st_mtime_ns, relative_path, aliases)
    except OSError:
        return None


@st.cache_data(show_spinner=False, max_entries=24)
def _read_csv(path: Path, modified_ns: int, relative_path: str, aliases: dict[str, str]) -> pd.DataFrame | None:
    try:
        frame = pd.read_csv(path, dtype={"clinic_id": "string"}).rename(columns=aliases)
        if "clinic_id" in frame:
            frame["clinic_id"] = frame["clinic_id"].str.strip()
        if aliases and relative_path == "outputs/routing_results.csv" and "route_coords" in frame:
            frame["route_geometry"] = frame.pop("route_coords").map(_route_geometry)
        if relative_path == "outputs/simulation_results.csv":
            frame = frame.drop(columns=["route_coords"], errors="ignore")
        return frame
    except (OSError, pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeError):
        return None


def _route_geometry(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    try:
        points = literal_eval(value)
        if not isinstance(points, (list, tuple)) or len(points) < 2:
            return None
        return json.dumps({
            "type": "LineString",
            "coordinates": [[float(lon), float(lat)] for lat, lon in points],
        }, allow_nan=False)
    except (ValueError, TypeError, SyntaxError):
        return None


def data_status(relative_path: str) -> str:
    """Return a short availability message for an optional project CSV."""
    path = PROJECT_ROOT / relative_path
    if not path.exists():
        return "Awaiting data from the project team."
    try:
        frame = pd.read_csv(path)
        if frame.empty:
            return "Awaiting data from the project team."
    except Exception:
        return "The dataset could not be read."
    return "Dataset loaded."



def load_display_clinics() -> pd.DataFrame:
    """Use the demonstration inventory only until team clinic records are available."""
    clinics = load_clinics()
    if clinics.empty:
        return clinics
    real_clinics = clinics.loc[~clinics["is_demonstration"]]
    return real_clinics if not real_clinics.empty else clinics


def file_stamp(relative_path: str) -> float:
    """Modification time of a project file, used to refresh cached results when data changes."""
    path = PROJECT_ROOT / relative_path
    return path.stat().st_mtime if path.exists() else 0.0
