"""Health-system scenario model.

Every scenario is computed on the same population grid and clinic inventory, so results
for different scenarios are directly comparable. Population demand is split between the
open clinics around each grid cell (nearer and larger clinics attract more patients, and
patients shift away from clinics that are already overloaded); each clinic is then treated as a queue with a fixed
number of servers (Erlang C). A clinic whose demand exceeds its capacity has no stable
queue, so it is reported as overloaded instead of being given a waiting time.
Travel time starts from the road-network time stored in the accessibility grid and grows
with the extra straight-line distance to the nearest open clinic.

Capacity, service time and visit rates are planning assumptions, not measurements.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from utils.configuration import (
    CROWDING_ITERATIONS,
    DEFAULT_OPERATING_HOURS,
    DEFAULT_SERVERS_PER_CLINIC,
    DEFAULT_SERVICE_MINUTES,
    HIGH_ACCESS_MINUTES,
    LONG_WAIT_MINUTES,
    PATIENT_CHOICE_DECAY_KM,
    PATIENT_CHOICE_MAX_KM,
    MODERATE_ACCESS_MINUTES,
    ROAD_MINUTES_PER_KM,
    VISITS_PER_PERSON_PER_YEAR,
    WAIT_CAP_MINUTES,
)

PRESETS = {
    "Normal Day": (1.0, 1.0),
    "Peak Demand": (1.6, 0.85),
    "Dust Storm": (1.9, 0.7),
}


@dataclass(frozen=True)
class Assumptions:
    visits_per_person_year: float = VISITS_PER_PERSON_PER_YEAR
    servers_per_clinic: int = DEFAULT_SERVERS_PER_CLINIC
    service_minutes: float = DEFAULT_SERVICE_MINUTES
    operating_hours: float = DEFAULT_OPERATING_HOURS


@dataclass(frozen=True)
class ScenarioInputs:
    name: str = "Custom"
    demand_multiplier: float = 1.0
    speed_factor: float = 1.0
    closed_districts: tuple[str, ...] = ()
    closure_percent: int = 0
    relief_district: str | None = None
    relief_clinics: int = 0


@dataclass
class ScenarioResult:
    inputs: ScenarioInputs
    kpis: dict[str, float]
    clinics: pd.DataFrame
    districts: pd.DataFrame
    access_bands: dict[str, float]
    closed_count: int = 0
    added_count: int = 0
    notes: list[str] = field(default_factory=list)


@dataclass
class ScenarioContext:
    ids: np.ndarray
    names: np.ndarray
    districts: np.ndarray
    distance: np.ndarray            # clinics x cells, km
    attraction: np.ndarray          # distance decay of patient choice, clinics x cells
    population: np.ndarray          # reachable cells
    base_minutes: np.ndarray
    nearest_all: np.ndarray         # km to the nearest clinic when every clinic is open
    cell_district: np.ndarray
    unreachable_population: float
    busiest_first: np.ndarray       # clinic indices ordered by baseline demand


def _to_km(latitude: np.ndarray, longitude: np.ndarray) -> np.ndarray:
    return np.column_stack([longitude * 111.32 * np.cos(np.radians(33.3)), latitude * 110.57])


def build_context(clinics: pd.DataFrame, grid: pd.DataFrame) -> ScenarioContext:
    located = clinics.dropna(subset=["lat", "lon"]).drop_duplicates("clinic_id").reset_index(drop=True)
    cells = grid.dropna(subset=["latitude", "longitude", "estimated_population"]).copy()
    minutes = pd.to_numeric(cells["nearest_health_center_minutes"], errors="coerce")
    unreachable = float(cells.loc[minutes.isna(), "estimated_population"].sum())
    cells, minutes = cells.loc[minutes.notna()], minutes.dropna()

    clinic_xy = _to_km(located["lat"].to_numpy(float), located["lon"].to_numpy(float))
    cell_xy = _to_km(cells["latitude"].to_numpy(float), cells["longitude"].to_numpy(float))
    distance = np.sqrt(((clinic_xy[:, None, :] - cell_xy[None, :, :]) ** 2).sum(axis=2)).astype(np.float32)
    districts = located["district"].astype(str).to_numpy()
    context = ScenarioContext(
        ids=located["clinic_id"].astype(str).to_numpy(), names=located["name"].astype(str).to_numpy(),
        districts=districts, distance=distance, attraction=np.exp(-distance / PATIENT_CHOICE_DECAY_KM), population=cells["estimated_population"].to_numpy(float),
        base_minutes=minutes.to_numpy(float), nearest_all=distance.min(axis=0),
        cell_district=districts[distance.argmin(axis=0)], unreachable_population=unreachable,
        busiest_first=np.arange(len(located)),
    )
    share = _allocate(context, np.ones(len(located), bool), np.ones(len(located)))
    visits = (share * context.population * VISITS_PER_PERSON_PER_YEAR / 365).sum(axis=1)
    context.busiest_first = np.argsort(-visits)
    return context


def _allocate(
    ctx: ScenarioContext, open_: np.ndarray, units: np.ndarray,
    demand: np.ndarray | None = None, capacity_day: np.ndarray | None = None,
) -> np.ndarray:
    """Share of each cell's demand going to each clinic (clinics x cells).

    With demand and capacity given, patients are shifted away from overloaded clinics.
    """
    weight = ctx.attraction * (ctx.distance <= PATIENT_CHOICE_MAX_KM) * (open_ * units)[:, None]
    lonely = weight.sum(axis=0) == 0
    if lonely.any():  # nothing open within reach: everyone goes to the nearest open clinic
        masked = np.where(open_[:, None], ctx.distance[:, lonely], np.inf)
        weight[masked.argmin(axis=0), np.flatnonzero(lonely)] = 1
    crowding = np.ones(len(open_))
    for _ in range(CROWDING_ITERATIONS if capacity_day is not None else 1):
        share = weight * crowding[:, None]
        share /= share.sum(axis=0)
        if capacity_day is None:
            break
        load = (share * demand).sum(axis=1) / np.maximum(capacity_day, 1e-9)
        crowding = np.sqrt(crowding * 1 / np.maximum(1, load) ** 2)
    return share


def erlang_wait_minutes(arrivals_h: np.ndarray, servers: np.ndarray, service_rate_h: float) -> np.ndarray:
    """Mean wait per patient (Erlang C). Returns NaN where demand reaches capacity (no stable queue)."""
    capacity = servers * service_rate_h
    utilization = np.divide(arrivals_h, capacity, out=np.zeros_like(arrivals_h), where=capacity > 0)
    stable = utilization < 1
    safe = np.where(stable, utilization, 0.0)
    offered = safe * servers
    blocking = np.ones_like(offered)
    for k in range(1, int(servers.max()) + 1):
        blocking = np.where(k <= servers, offered * blocking / (k + offered * blocking), blocking)
    wait_probability = blocking / (1 - safe * (1 - blocking))
    wait = wait_probability / np.maximum(capacity - safe * capacity, 1e-9) * 60
    return np.where(stable, np.where(arrivals_h > 0, wait, 0.0), np.nan)


def _district_row(frame: pd.DataFrame) -> pd.Series:
    visits = frame["daily_visits"].sum()
    safe = max(visits, 1e-9)
    return pd.Series({
        "clinics": len(frame),
        "daily_visits": visits,
        "wait_min": (frame["daily_visits"] * frame["wait_min"]).sum() / safe,
        "overloaded": int((frame["utilization"] >= 100).sum()),
        "long_wait_visit_share": frame.loc[~(frame["wait_min"] <= LONG_WAIT_MINUTES), "daily_visits"].sum() / safe * 100,
    })


def simulate(ctx: ScenarioContext, scenario: ScenarioInputs, a: Assumptions = Assumptions()) -> ScenarioResult:
    count = len(ctx.ids)
    open_, units = np.ones(count, bool), np.ones(count)
    notes = []
    if scenario.closure_percent and scenario.closed_districts:
        for district in scenario.closed_districts:
            ranked = [i for i in ctx.busiest_first if ctx.districts[i] == district]
            open_[ranked[: round(len(ranked) * scenario.closure_percent / 100)]] = False
    if not open_.any():
        raise ValueError("Every clinic is closed in this scenario.")
    if scenario.relief_clinics and scenario.relief_district:
        ranked = [i for i in ctx.busiest_first if ctx.districts[i] == scenario.relief_district and open_[i]]
        if ranked:
            for turn in range(scenario.relief_clinics):
                units[ranked[turn % len(ranked)]] += 1
        else:
            notes.append(f"No open clinic in {scenario.relief_district} to add relief clinics beside.")

    demand = ctx.population * a.visits_per_person_year / 365 * scenario.demand_multiplier
    servers = a.servers_per_clinic * units
    service_rate = 60 / a.service_minutes
    capacity_day = servers * service_rate * a.operating_hours
    share = _allocate(ctx, open_, units, demand, capacity_day)
    visits = (share * demand).sum(axis=1) * open_
    arrivals_h = visits / a.operating_hours
    raw_wait = erlang_wait_minutes(arrivals_h, servers, service_rate)
    wait = np.where(open_, np.minimum(np.nan_to_num(raw_wait, nan=WAIT_CAP_MINUTES), WAIT_CAP_MINUTES), np.nan)
    utilization = np.divide(visits, capacity_day, out=np.zeros(count), where=capacity_day > 0)

    nearest_open = np.where(open_[:, None], ctx.distance, np.inf).min(axis=0)
    extra_km = np.maximum(0, nearest_open - ctx.nearest_all)
    minutes = (ctx.base_minutes + extra_km * ROAD_MINUTES_PER_KM) / scenario.speed_factor
    used_extra = (share * np.maximum(0, ctx.distance - ctx.nearest_all)).sum(axis=0)
    used_minutes = (ctx.base_minutes + used_extra * ROAD_MINUTES_PER_KM) / scenario.speed_factor

    people = ctx.population.sum()
    all_people = people + ctx.unreachable_population
    total_visits = visits.sum()
    avg_travel = float((ctx.population * used_minutes).sum() / people)
    avg_wait = float(np.nansum(visits * wait) / total_visits)
    long_wait = open_ & ~(wait <= LONG_WAIT_MINUTES)
    served_capacity = capacity_day[open_].sum()
    overloaded = open_ & (utilization >= 1)
    bands = {
        f"Up to {HIGH_ACCESS_MINUTES} min": float(ctx.population[minutes <= HIGH_ACCESS_MINUTES].sum() / all_people * 100),
        f"{HIGH_ACCESS_MINUTES}-{MODERATE_ACCESS_MINUTES} min": float(ctx.population[
            (minutes > HIGH_ACCESS_MINUTES) & (minutes <= MODERATE_ACCESS_MINUTES)].sum() / all_people * 100),
        f"Over {MODERATE_ACCESS_MINUTES} min": float(ctx.population[minutes > MODERATE_ACCESS_MINUTES].sum() / all_people * 100),
        "Not reachable": float(ctx.unreachable_population / all_people * 100),
    }
    kpis = {
        "daily_visits": float(total_visits),
        "utilization": float(total_visits / served_capacity * 100),
        "avg_wait": avg_wait,
        "avg_travel": avg_travel,
        "avg_total": avg_wait + avg_travel,
        "overloaded_clinics": int(overloaded.sum()),
        "overloaded_visit_share": float(visits[overloaded].sum() / total_visits * 100),
        "long_wait_visit_share": float(visits[long_wait].sum() / total_visits * 100),
        "overloaded_share": float(overloaded.sum() / open_.sum() * 100),
        "unserved_per_day": float(np.maximum(0, visits - capacity_day).sum()),
        "high_access_share": bands[f"Up to {HIGH_ACCESS_MINUTES} min"],
        "poor_access_share": bands[f"Over {MODERATE_ACCESS_MINUTES} min"],
        "open_clinics": int(open_.sum()),
    }
    clinics = pd.DataFrame({
        "clinic_id": ctx.ids, "name": ctx.names, "district": ctx.districts, "open": open_, "units": units,
        "daily_visits": visits, "utilization": utilization * 100, "wait_min": wait,
    })
    live = clinics.loc[clinics["open"]]
    districts = live.groupby("district").apply(_district_row, include_groups=False).reset_index()
    districts["utilization"] = (
        live.groupby("district")["daily_visits"].sum() / pd.Series(capacity_day[open_], index=live.index)
        .groupby(live["district"]).sum()
    ).mul(100).reindex(districts["district"]).to_numpy()
    travel = pd.DataFrame({"district": ctx.cell_district, "minutes": used_minutes, "population": ctx.population})
    travel = travel.groupby("district").apply(
        lambda frame: np.average(frame["minutes"], weights=frame["population"]), include_groups=False,
    ).rename("travel_min").reset_index()
    districts = districts.merge(travel, on="district", how="left")
    districts["total_min"] = districts["wait_min"] + districts["travel_min"]
    return ScenarioResult(
        scenario, kpis, clinics, districts, bands,
        closed_count=int((~open_).sum()), added_count=int((units - 1).sum()), notes=notes,
    )
