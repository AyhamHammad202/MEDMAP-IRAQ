"""The interactive Arabic clinic map shown on the Clinic Map page.

The page layout lives in fast_map.html. This module fills it with the project's
clinic inventory and the indicators from components.atlas import map_head
from utils.clinic_analysis.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from components.atlas import map_head
from utils.clinic_analysis import load_clinic_analysis
from utils.data_loader import CLINIC_DATA_PATH, PROJECT_ROOT, load_display_clinics

TEMPLATE = Path(__file__).with_name("fast_map.html")
# Optional fields: add them to data/clinics_clean.json and the map shows them.
OPTIONAL_FIELDS = ("opens", "closes", "closed_days", "rating", "phone")


def _number(value: object) -> int | None:
    return None if value is None or pd.isna(value) else int(round(float(value)))


def _extras() -> dict[str, dict]:
    records = json.loads((PROJECT_ROOT / CLINIC_DATA_PATH).read_text(encoding="utf-8-sig"))
    return {
        str(row.get("clinic_id") or row.get("id")): {key: row.get(key) for key in OPTIONAL_FIELDS}
        for row in records
    }


def build_records(clinics: pd.DataFrame, analysis: pd.DataFrame, extras: dict[str, dict]) -> list[dict]:
    records = []
    for row in clinics.dropna(subset=["lat", "lon"]).itertuples(index=False):
        a = analysis.loc[row.clinic_id] if row.clinic_id in analysis.index else {}
        extra = extras.get(row.clinic_id, {})
        records.append({
            "id": str(row.clinic_id),
            "name": row.name,
            "lat": float(row.lat),
            "lon": float(row.lon),
            "district": row.district,
            "spec": "" if row.specialty == "Other" else row.specialty,
            "pressure": _number(a.get("pressure_percentile")),
            "access": _number(a.get("high_access_share")),
            "services": _number(a.get("service_percentile")),
            "residents": _number(a.get("residents_served")),
            "same": _number(a.get("same_specialty_nearby")),
            "opens": extra.get("opens"),
            "closes": extra.get("closes"),
            "closed_days": extra.get("closed_days") or [],
            "rating": extra.get("rating"),
            "phone": extra.get("phone"),
        })
    return records


def fast_map_html(search=None) -> str:
    records = build_records(load_display_clinics(), load_clinic_analysis(), _extras())
    data = json.dumps(records, ensure_ascii=False, allow_nan=False).replace("<", "\\u003c")
    initial = json.dumps(search, ensure_ascii=False).replace("<", "\\u003c")
    return (TEMPLATE.read_text(encoding="utf-8").replace("__MAP_HEAD__", map_head())
            .replace("__INITIAL__", initial).replace("__DATA__", data))
