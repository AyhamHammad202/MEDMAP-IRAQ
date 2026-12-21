from __future__ import annotations

from math import asin, cos, radians, sin, sqrt
from typing import Mapping, Sequence

import pandas as pd

Coordinate = tuple[float, float]


def get_route(
    user_lat: float,
    user_lon: float,
    clinic_lat: float,
    clinic_lon: float,
    route_coordinates: Sequence[Coordinate] | None = None,
) -> tuple[list[Coordinate], float]:
    """Return [(lat, lon), ...] route coordinates and a straight-line time placeholder."""
    coordinates = (
        [(float(lat), float(lon)) for lat, lon in route_coordinates]
        if route_coordinates
        else [(float(user_lat), float(user_lon)), (float(clinic_lat), float(clinic_lon))]
    )
    if len(coordinates) < 2:
        coordinates = [(float(user_lat), float(user_lon)), (float(clinic_lat), float(clinic_lon))]

    lat1, lon1 = radians(user_lat), radians(user_lon)
    lat2, lon2 = radians(clinic_lat), radians(clinic_lon)
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1
    haversine = sin(delta_lat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(delta_lon / 2) ** 2
    distance_km = 6371.0 * 2 * asin(sqrt(haversine))
    travel_minutes = distance_km / 25.0 * 60.0
    return coordinates, round(travel_minutes, 1)


def get_waiting_time(
    clinic_id: str,
    scenario: Mapping[str, object] | str | None,
) -> float:
    """Return a clearly simulated placeholder waiting time for Student 3 integration."""
    if isinstance(scenario, Mapping):
        peak_hours = bool(scenario.get("peak_hours", False))
        dust_storm = bool(scenario.get("dust_storm", False))
    else:
        scenario_text = str(scenario or "").lower()
        peak_hours = "peak" in scenario_text
        dust_storm = "dust" in scenario_text
    base_minutes = 12.0
    return base_minutes + (10.0 if peak_hours else 0.0) + (5.0 if dust_storm else 0.0)


def get_underserved_areas() -> pd.DataFrame:
    """Return an empty Student 2 result frame until its analysis is connected."""
    return pd.DataFrame(columns=["area", "geometry", "accessibility_status"])
