from dataclasses import dataclass
from math import isfinite

import pandas as pd

from utils.data_loader import load_csv


@dataclass(frozen=True)
class ClinicResult:
    travel_minutes: float | None = None
    waiting_minutes: float | None = None
    route_geometry: str | None = None

    def labels(self) -> dict[str, str]:
        labels = {}
        if self.travel_minutes is not None:
            labels["Reported travel time"] = f"{self.travel_minutes:g} min"
        if self.waiting_minutes is not None:
            labels["Simulated waiting time"] = f"{self.waiting_minutes:g} min"
        return labels


def _minutes(value: object) -> float | None:
    try:
        minutes = float(value)
    except (TypeError, ValueError):
        return None
    return minutes if isfinite(minutes) and minutes >= 0 else None


def _routes_by_clinic(origin: tuple[float, float] | None) -> dict[str, tuple[float | None, str | None]]:
    routes = load_csv("outputs/routing_results.csv")
    if routes is None or "clinic_id" not in routes:
        return {}
    if origin is not None:
        if not {"origin_lat", "origin_lon"}.issubset(routes.columns):
            return {}
        latitude = pd.to_numeric(routes["origin_lat"], errors="coerce")
        longitude = pd.to_numeric(routes["origin_lon"], errors="coerce")
        routes = routes.loc[(latitude.sub(origin[0]).abs() <= 0.00001)
                            & (longitude.sub(origin[1]).abs() <= 0.00001)]

    results = {}
    for row in routes.dropna(subset=["clinic_id"]).itertuples(index=False):
        travel = _minutes(getattr(row, "travel_time", None))
        geometry = getattr(row, "route_geometry", None)
        geometry = geometry if isinstance(geometry, str) and geometry.strip() else None
        if travel is not None or geometry is not None:
            results[row.clinic_id] = (travel, geometry)
    return results


def load_clinic_results(origin: tuple[float, float] | None) -> dict[str, ClinicResult]:
    """Read Student 3 outputs for display, matching rows by the source clinic ID."""
    routes = _routes_by_clinic(origin)
    simulations = load_csv("outputs/simulation_results.csv")
    waits = {}
    if simulations is not None and {"clinic_id", "simulated_waiting_time"}.issubset(simulations.columns):
        for clinic_id, value in simulations[["clinic_id", "simulated_waiting_time"]].dropna().itertuples(
            index=False, name=None,
        ):
            waiting = _minutes(value)
            if waiting is not None:
                waits[clinic_id] = waiting
    results = {}
    for clinic_id in routes.keys() | waits.keys():
        travel, geometry = routes.get(clinic_id, (None, None))
        results[clinic_id] = ClinicResult(travel, waits.get(clinic_id), geometry)
    return results
