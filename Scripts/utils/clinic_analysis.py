"""Per-clinic analysis built only from the project's own datasets.

Demand pressure, accessibility and service availability come from the population
grid (population_accessibility.csv) and the clinic inventory. Capacity and
opening status are reported only when the inventory contains them; they are
never invented. The one planning assumption, visits per person per year, is
set in utils/configuration.py and shown wherever it is used.
"""
from __future__ import annotations

import sqlite3

import numpy as np
import pandas as pd
import streamlit as st

from utils.configuration import (
    CATCHMENT_RADIUS_KM,
    POPULATION_POINTS_PATH,
    ROAD_DATABASE_PATH,
    SERVICE_RADIUS_KM,
    VISITS_PER_PERSON_PER_YEAR,
)
from utils.data_loader import PROJECT_ROOT, file_stamp, load_clinics, load_csv

UNKNOWN_SPECIALTIES = {"", "other", "unknown", "غير محدد"}
HIGH_ACCESS = "High Accessibility"


def _to_km(latitude: np.ndarray, longitude: np.ndarray) -> np.ndarray:
    """Project degrees to kilometres around Baghdad (accurate to well under 1% here)."""
    return np.column_stack([longitude * 111.32 * np.cos(np.radians(33.3)), latitude * 110.57])


def _distances(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return np.sqrt(((a[:, None, :] - b[None, :, :]) ** 2).sum(axis=2))


def _tercile(values: pd.Series, labels: tuple[str, str, str]) -> pd.Series:
    low, high = values.quantile([1 / 3, 2 / 3])
    return values.map(lambda value: labels[0] if value < low else labels[2] if value >= high else labels[1])


def _road_distances() -> dict[str, float]:
    path = PROJECT_ROOT / ROAD_DATABASE_PATH
    if not path.exists():
        return {}
    try:
        with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as connection:
            rows = connection.execute(
                "SELECT center_id, distance_to_road_meters FROM health_center_road_mapping"
            ).fetchall()
    except sqlite3.Error:
        return {}
    return {str(center): float(meters) for center, meters in rows if meters is not None}


def compute_clinic_analysis(clinics: pd.DataFrame, population: pd.DataFrame | None) -> pd.DataFrame:
    """Return one row of indicators per clinic, indexed by clinic_id."""
    located = clinics.dropna(subset=["lat", "lon"]).copy()
    located["clinic_id"] = located["clinic_id"].astype(str)
    located = located.drop_duplicates("clinic_id").reset_index(drop=True)
    result = pd.DataFrame(index=located["clinic_id"])
    if located.empty:
        return result

    clinic_xy = _to_km(located["lat"].to_numpy(float), located["lon"].to_numpy(float))
    specialty = located["specialty"].fillna("").astype(str).str.strip()
    reported = ~specialty.str.casefold().isin(UNKNOWN_SPECIALTIES)

    # Service availability: other clinics and specialties around each clinic.
    between = _distances(clinic_xy, clinic_xy)
    near = between <= SERVICE_RADIUS_KM
    codes = pd.factorize(specialty.where(reported))[0]
    specialties_nearby, same_specialty = [], []
    for index in range(len(located)):
        around = near[index] & reported.to_numpy()
        specialties_nearby.append(len({code for code in codes[around] if code >= 0}))
        same_specialty.append(
            int((around & (codes == codes[index])).sum() - 1) if reported.iloc[index] else np.nan
        )
    result["clinics_nearby"] = near.sum(axis=1) - 1
    result["specialties_nearby"] = specialties_nearby
    result["same_specialty_nearby"] = same_specialty
    result["specialty_reported"] = reported.to_numpy()
    result["service_level"] = _tercile(result["specialties_nearby"], ("Limited", "Moderate", "Wide")).to_numpy()
    result["service_percentile"] = result["specialties_nearby"].rank(pct=True).mul(100).round().to_numpy()

    # Demand and accessibility from the population grid.
    for column in ("residents_served", "pressure_level", "pressure_percentile", "expected_daily_visits",
                   "avg_travel_minutes", "high_access_share", "unreachable_share", "access_level"):
        result[column] = np.nan
    if population is not None and {"latitude", "longitude", "estimated_population"}.issubset(population.columns):
        grid = population.dropna(subset=["latitude", "longitude", "estimated_population"]).reset_index(drop=True)
        weight = grid["estimated_population"].to_numpy(float)
        to_cell = _distances(clinic_xy, _to_km(grid["latitude"].to_numpy(float), grid["longitude"].to_numpy(float)))
        inside = to_cell <= CATCHMENT_RADIUS_KM
        clinics_per_cell = inside.sum(axis=0)
        share = np.divide(weight, clinics_per_cell, out=np.zeros_like(weight), where=clinics_per_cell > 0)
        served = (inside * share).sum(axis=1)
        result["residents_served"] = served
        result["pressure_percentile"] = pd.Series(served).rank(pct=True).mul(100).round().to_numpy()
        result["pressure_level"] = _tercile(pd.Series(served), ("Low", "Moderate", "High")).to_numpy()
        result["expected_daily_visits"] = served * VISITS_PER_PERSON_PER_YEAR / 365

        minutes = pd.to_numeric(grid.get("nearest_health_center_minutes"), errors="coerce").to_numpy(float)
        level = grid.get("accessibility_level", pd.Series("", index=grid.index)).astype(str).to_numpy()
        for index in range(len(located)):
            cells = inside[index]
            people = weight[cells].sum()
            if people <= 0:
                continue
            timed = cells & ~np.isnan(minutes)
            result.iloc[index, result.columns.get_loc("avg_travel_minutes")] = (
                np.average(minutes[timed], weights=weight[timed]) if weight[timed].sum() > 0 else np.nan
            )
            result.iloc[index, result.columns.get_loc("high_access_share")] = (
                weight[cells & (level == HIGH_ACCESS)].sum() / people * 100
            )
            result.iloc[index, result.columns.get_loc("unreachable_share")] = (
                weight[cells & np.isnan(minutes)].sum() / people * 100
            )
        share_high = result["high_access_share"]
        result["access_level"] = np.where(
            share_high.isna(), None,
            np.where(share_high >= 80, "High", np.where(share_high >= 50, "Moderate", "Low")),
        )

    # Capacity fit uses reported capacity only.
    capacity = located["capacity"].to_numpy(float)
    result["capacity"] = capacity
    ratio = capacity / result["expected_daily_visits"].replace(0, np.nan).to_numpy(float)
    result["capacity_fit"] = np.where(
        np.isnan(ratio), None, np.where(ratio >= 1.2, "Sufficient", np.where(ratio >= 0.8, "Tight", "Insufficient")),
    )

    # District context and road-network distance.
    per_district = located["district"].value_counts()
    ranks = per_district.rank(ascending=False, method="min").astype(int)
    result["district_clinics"] = located["district"].map(per_district).to_numpy()
    result["district_rank"] = located["district"].map(ranks).to_numpy()
    result["districts_total"] = int(per_district.size)
    roads = _road_distances()
    result["road_distance_m"] = [roads.get(clinic_id, np.nan) for clinic_id in result.index]
    result["facility_type"] = np.where(
        located["name"].str.contains(r"center|centre|مركز|مجمع", case=False, regex=True), "Medical center", "Clinic",
    )
    return result


@st.cache_data(show_spinner=False)
def _cached(clinic_stamp: float, population_stamp: float) -> pd.DataFrame:
    return compute_clinic_analysis(load_clinics(), load_csv(POPULATION_POINTS_PATH))


def load_clinic_analysis() -> pd.DataFrame:
    """Indicators for every mapped clinic, recomputed when the source files change."""
    from utils.data_loader import CLINIC_DATA_PATH
    return _cached(file_stamp(CLINIC_DATA_PATH), file_stamp(POPULATION_POINTS_PATH))
