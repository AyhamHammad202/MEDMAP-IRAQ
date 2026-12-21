"""HTML information card for one clinic, used in the map popup and the details panel."""
from __future__ import annotations

from html import escape

import pandas as pd

from utils.clinic_results import ClinicResult
from utils.configuration import CATCHMENT_RADIUS_KM, SERVICE_RADIUS_KM, VISITS_PER_PERSON_PER_YEAR

TEAL, AMBER, ROSE, GREY = "teal", "amber", "rose", "grey"
TONES = {
    "High pressure": ROSE, "Moderate pressure": AMBER, "Low pressure": TEAL,
    "High": TEAL, "Moderate": AMBER, "Low": ROSE,
    "Wide": TEAL, "Limited": ROSE,
    "Sufficient": TEAL, "Tight": AMBER, "Insufficient": ROSE,
}
# Class-based styling keeps each popup small: the stylesheet is added once per map or page.
CARD_CSS = """
.mm{font-family:'Segoe UI',Tahoma,Arial,sans-serif;color:#29364D;width:100%}
.mm-h{background:linear-gradient(135deg,#403568,#7656B5);color:#fff;border-radius:12px 12px 0 0;padding:10px 14px}
.mm-n{font-size:14.5px;font-weight:700;line-height:1.3}
.mm-c{display:flex;flex-wrap:wrap;gap:5px;margin-top:6px}
.mm-c span{background:rgba(255,255,255,.18);border-radius:999px;padding:2px 10px;font-size:11px;font-weight:600}
.mm-b{border:1px solid #ECEAF4;border-top:0;border-radius:0 0 12px 12px;padding:8px 14px 10px;background:#fff}
.mm-f{display:grid;grid-template-columns:1fr 1fr;gap:6px 12px;padding-bottom:8px}
.mm-f small{display:block;color:#85899A;font-size:10.5px}
.mm-f b{color:#2A2150;font-size:12.5px}
.mm-t{font-size:10.5px;font-weight:700;color:#7656B5;letter-spacing:.04em;margin-bottom:2px}
.mm-i{padding:7px 0;border-top:1px solid #ECEAF4}
.mm-r{display:flex;justify-content:space-between;align-items:center;gap:8px}
.mm-r b{color:#2A2150;font-size:12.5px}
.mm-p{border-radius:999px;padding:2px 10px;font-size:11px;font-weight:700;white-space:nowrap}
.mm-l{height:5px;background:#ECEAF4;border-radius:5px;margin:4px 0 3px}
.mm-l i{display:block;height:5px;border-radius:5px}
.mm-x{color:#5F6678;font-size:11px;line-height:1.4}
.mm-k{margin-top:6px;background:#F0EBFA;color:#403568;border-radius:10px;padding:8px 10px;font-size:11.5px;font-weight:600}
.mm-e{margin-top:8px;color:#5F6678;font-size:11.5px}
.teal.mm-p{background:#DFF2F0;color:#1F6F6B}.teal i{background:#1F6F6B}
.amber.mm-p{background:#FFF1CF;color:#8A5A00}.amber i{background:#8A5A00}
.rose.mm-p{background:#FBE3E9;color:#A23550}.rose i{background:#A23550}
.grey.mm-p{background:#EEF0F5;color:#5F6678}.grey i{background:#9AA0B2}
"""


def _safe(value: object) -> str:
    return escape(str(value))


def _present(value: object) -> bool:
    return value is not None and not (isinstance(value, float) and pd.isna(value)) and value is not pd.NA


def _indicator(title: str, label: str, tone: str, percent: float | None, note: str) -> str:
    width = 0 if percent is None else max(0, min(100, percent))
    return (f"<div class='mm-i'><div class='mm-r'><b>{_safe(title)}</b>"
            f"<span class='mm-p {tone}'>{_safe(label)}</span></div>"
            f"<div class='mm-l {tone}'><i style='width:{width:.0f}%'></i></div><div class='mm-x'>{note}</div></div>")


def _fact(label: str, value: str) -> str:
    return f"<div><small>{_safe(label)}</small><b dir='auto'>{value}</b></div>"


def _indicators(a: pd.Series) -> list[str]:
    rows = []

    if _present(a.get("residents_served")):
        level = f"{a['pressure_level']} pressure"
        tone = TONES[level]
        rows.append(_indicator(
            "Demand pressure", level, tone, a["pressure_percentile"],
            f"About {a['residents_served']:,.0f} residents share its {CATCHMENT_RADIUS_KM:g} km area "
            f"(more than {a['pressure_percentile']:.0f}% of clinics).",
        ))

    if _present(a.get("capacity_fit")):
        tone = TONES[a["capacity_fit"]]
        rows.append(_indicator(
            "Capacity vs expected demand", a["capacity_fit"], tone, None,
            f"Reported capacity {a['capacity']:g} against about {a['expected_daily_visits']:.0f} expected visits a day.",
        ))
    else:
        demand = (f" Expected demand: about {a['expected_daily_visits']:.0f} visits a day "
                  f"(assumes {VISITS_PER_PERSON_PER_YEAR:g} visits per person a year)."
                  if _present(a.get("expected_daily_visits")) else "")
        rows.append(_indicator(
            "Capacity vs expected demand", "Capacity not reported", GREY, None,
            "No capacity is recorded, so the fit cannot be judged." + demand,
        ))

    if _present(a.get("access_level")):
        tone = TONES[a["access_level"]]
        minutes = (f"Average {a['avg_travel_minutes']:.1f} min to the nearest center" if _present(a.get("avg_travel_minutes"))
                   else "Travel time unavailable")
        road = f" · {a['road_distance_m']:.0f} m from the road network" if _present(a.get("road_distance_m")) else ""
        rows.append(_indicator(
            "Accessibility", f"{a['access_level']} accessibility", tone, a["high_access_share"],
            f"{a['high_access_share']:.0f}% of nearby residents have high accessibility. {minutes}{road}.",
        ))

    level = a.get("service_level")
    if _present(level):
        tone = TONES[level]
        same = (f" {int(a['same_specialty_nearby'])} other clinics offer the same specialty."
                if _present(a.get("same_specialty_nearby")) else " Its specialty is not reported.")
        rows.append(_indicator(
            "Service availability", f"{level} services", tone, a["service_percentile"],
            f"{int(a['specialties_nearby'])} specialties and {int(a['clinics_nearby'])} other clinics "
            f"within {SERVICE_RADIUS_KM:g} km.{same}",
        ))
    return rows


def _insight(a: pd.Series) -> str | None:
    if not _present(a.get("pressure_level")):
        return None
    pressure, access = a["pressure_level"], a.get("access_level")
    if pressure == "High" and a.get("service_level") == "Limited":
        return "Priority area: high demand with few services nearby."
    if pressure == "High":
        return "Busy catchment: many residents rely on this clinic and its neighbours."
    if access == "Low":
        return "Residents nearby have limited access to health centers."
    if pressure == "Low":
        return "Light demand: the clinic has room to take more patients."
    return "Demand and access are within the typical range for Baghdad."


def clinic_card_html(row: pd.Series, analysis: pd.Series | None, result: ClinicResult | None = None) -> str:
    """Return the card markup. Pair it with CARD_CSS in the page or map that shows it."""
    chips = [row["specialty"] if row["specialty"] not in ("Other", "") and _present(row["specialty"])
             else "Specialty not reported"]
    if analysis is not None and _present(analysis.get("facility_type")):
        chips.append(analysis["facility_type"])
    if row["is_demonstration"]:
        chips.append("DEMO DATA")

    coordinates = (f"{float(row['lat']):.5f}, {float(row['lon']):.5f}"
                   if _present(row["lat"]) and _present(row["lon"]) else "Unavailable")
    capacity = f"{row['capacity']:g}" if _present(row["capacity"]) else "Not reported"
    facts = "".join([
        _fact("District", _safe(row["district"])), _fact("Status", "Not reported"),
        _fact("Coordinates", coordinates), _fact("Capacity", capacity),
    ])
    body = "".join(_indicators(analysis)) if analysis is not None else (
        "<div class='mm-i mm-x'>Analysis needs map coordinates for this clinic.</div>")
    insight = _insight(analysis) if analysis is not None else None
    extra = ""
    if result is not None and result.labels():
        extra = ("<div class='mm-e'>" +
                 "<br>".join(f"{_safe(k)}: <b>{_safe(v)}</b>" for k, v in result.labels().items()) + "</div>")
    return (
        f"<div class='mm'><div class='mm-h'><div class='mm-n' dir='auto'>{_safe(row['name'])}</div>"
        f"<div class='mm-c'>{''.join(f'<span dir=auto>{_safe(chip)}</span>' for chip in chips)}</div></div>"
        f"<div class='mm-b'><div class='mm-f'>{facts}</div><div class='mm-t'>CLINIC ANALYSIS</div>{body}"
        f"{f'<div class=mm-k>{_safe(insight)}</div>' if insight else ''}{extra}</div></div>"
    )
