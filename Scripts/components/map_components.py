from __future__ import annotations

import json
from html import escape
from math import isfinite

import folium
import pandas as pd
from branca.element import MacroElement, Template
from folium.plugins import HeatMap, MarkerCluster

from utils.clinic_results import ClinicResult
from utils.configuration import BAGHDAD_CENTER
from utils.data_loader import PROJECT_ROOT, STUDENT_RESULTS, load_csv


SELECTED_COLOR = "#403568"
ORIGIN_COLOR = "#166E80"
ROUTE_COLOR = "#315B97"
ACCESSIBILITY_LAYERS = (
    ("Travel-time zones", "travel_time_zones", "travel_time_geometry", "#7656B5"),
    ("Clinic coverage", "clinic_coverage", "coverage_geometry", "#267B78"),
    ("Underserved areas", "underserved_areas", "underserved_geometry", "#A25383"),
)
ENVIRONMENT_LAYERS = (
    ("Weather observations", "data/weather.geojson", "#267B78"),
    ("Air-quality observations", "data/air_quality.geojson", "#7656B5"),
)
GEOMETRY_DEPTHS = {
    "Point": 0, "MultiPoint": 1, "LineString": 1,
    "MultiLineString": 2, "Polygon": 2, "MultiPolygon": 3,
}
FEATURE_TOOLTIP = Template("""
    {% macro script(this, kwargs) %}
    {{ this._parent.get_name() }}.eachLayer(function (layer) {
        const fields = {
            name: "Name", time: "Observation time", area: "Area", zone: "Zone", clinic_id: "Clinic",
            travel_time: "Travel time (min)", travel_time_minutes: "Travel time (min)",
            minutes: "Minutes", coverage_area: "Coverage area", accessibility_status: "Status",
            weather_condition: "Conditions", temperature: "Temperature (°C)",
            wind_speed: "Wind speed (km/h)", air_quality_value: "Air quality",
            pm2_5: "PM2.5", pm10: "PM10"
        };
        const content = document.createElement("div");
        for (const [key, label] of Object.entries(fields)) {
            const value = layer.feature?.properties?.[key];
            if (typeof value !== "string" && typeof value !== "number") continue;
            const row = document.createElement("div");
            row.textContent = label + ": " + value;
            content.append(row);
        }
        if (content.childElementCount) layer.bindTooltip(content);
    });
    {% endmacro %}
""")


def baghdad_map() -> folium.Map:
    return folium.Map(location=BAGHDAD_CENTER, zoom_start=11, control_scale=True, prefer_canvas=True)


def has_coordinates(row: pd.Series) -> bool:
    return (
        pd.notna(row["lat"])
        and pd.notna(row["lon"])
        and -90 <= float(row["lat"]) <= 90
        and -180 <= float(row["lon"]) <= 180
    )


def _map_text(value: object) -> str:
    # Folium inserts these HTML strings into JavaScript template literals.
    return (escape(str(value)).replace("\\", "&#92;").replace("`", "&#96;")
            .replace("$", "&#36;").replace("\n", " ").replace("\r", " "))


def clinic_tooltip(row: pd.Series) -> str:
    label = f"{row['name']} · {row['clinic_id']}"
    return " ".join(label.split())


def clinic_specialty(specialty: str) -> str:
    return "Specialty not reported" if specialty == "Other" else specialty


CLINIC_RED = "#D32F2F"
CLINIC_RED_DARK = "#8E1B1B"
PIN_CSS = """
.mm-pin{position:relative;width:26px;height:26px;border-radius:50%;background:#D32F2F;border:2px solid #fff;
        box-shadow:0 2px 6px rgba(0,0,0,.35);box-sizing:border-box}
.mm-pin:before,.mm-pin:after{content:"";position:absolute;background:#fff;border-radius:1px}
.mm-pin:before{left:10px;top:5px;width:4px;height:12px}
.mm-pin:after{left:6px;top:9px;width:12px;height:4px}
.mm-pin.sel{width:36px;height:36px;background:#8E1B1B;border:3px solid #fff;
            box-shadow:0 0 0 4px rgba(211,47,47,.45),0 3px 10px rgba(0,0,0,.45)}
.mm-pin.sel:before{left:14px;top:7px;width:5px;height:18px}
.mm-pin.sel:after{left:7px;top:14px;width:19px;height:5px}
"""
CLUSTER_ICON = """
function (cluster) {
    const count = cluster.getChildCount();
    const size = count < 10 ? 34 : count < 100 ? 42 : 52;
    return L.divIcon({
        html: '<div style="width:' + size + 'px;height:' + size + 'px;line-height:' + size + 'px;border-radius:50%;'
            + 'background:rgba(211,47,47,.92);border:3px solid rgba(255,255,255,.9);color:#fff;'
            + 'font:700 13px Segoe UI,Arial,sans-serif;text-align:center;box-shadow:0 3px 10px rgba(142,27,27,.4)">'
            + count + '</div>',
        className: 'medmap-cluster', iconSize: [size, size]
    });
}
"""


def build_district_map(clinics: pd.DataFrame, origin: tuple[float, float] | None) -> tuple[folium.Map, dict[str, str]]:
    district_map = baghdad_map()
    locations = clinics.loc[clinics["lat"].between(-90, 90) & clinics["lon"].between(-180, 180)]
    groups = locations.groupby("district").agg(
        latitude=("lat", "median"), longitude=("lon", "median"), count=("clinic_id", "size"),
    )
    marker_ids = {}
    for index, (district, group) in enumerate(groups.iterrows()):
        tooltip = f"{district} ({int(group['count'])} clinics)"
        marker_ids[tooltip] = district
        folium.Marker(
            [group["latitude"], group["longitude"]],
            tooltip=_map_text(tooltip),
            icon=folium.DivIcon(
                class_name="medmap-district",
                html='<div style="display:grid;place-items:center;width:38px;height:38px;'
                     'border:2px solid white;border-radius:50%;background:#403568;'
                     f'color:white;font-weight:700;cursor:pointer">{int(group["count"])}</div>',
                icon_size=(38, 38), icon_anchor=(19, 19),
            ),
            z_index_offset=index,
        ).add_to(district_map)
    points = groups[["latitude", "longitude"]].values.tolist()
    if origin is not None:
        folium.CircleMarker(origin, radius=8, color=ORIGIN_COLOR, fill=True, tooltip="Your location").add_to(district_map)
        points.append(list(origin))
    if points:
        district_map.fit_bounds(points, max_zoom=13, padding=(35, 35))
    return district_map, marker_ids


def build_clinic_map(
    clinics: pd.DataFrame,
    selected_clinic_id: str | None,
    show_heatmap: bool = False,
    *,
    origin: tuple[float, float] | None = None,
    results: dict[str, ClinicResult] | None = None,
    accessibility: pd.DataFrame | None = None,
) -> folium.Map:
    clinic_map = baghdad_map()
    clinic_map.get_root().header.add_child(folium.Element(f"<style>{PIN_CSS}</style>"))
    heat_group = folium.FeatureGroup(name="Clinic density heatmap", show=show_heatmap)
    clinic_group = folium.FeatureGroup(name="Clinic locations")
    cluster = MarkerCluster(
        name="Grouped clinics", options={"maxClusterRadius": 42, "disableClusteringAtZoom": 15,
                                         "showCoverageOnHover": False, "chunkedLoading": True},
        icon_create_function=CLUSTER_ICON,
    ).add_to(clinic_group)
    selected_group = folium.FeatureGroup(name="Selected clinic")
    points = []
    legend = add_accessibility_layers(clinic_map, accessibility, show=False)
    legend.update(add_environment_layers(clinic_map, show=False))
    results = results or {}
    if clinics["is_demonstration"].any():
        legend["Clinic data"] = "DEMO DATA"

    for _, clinic in clinics.iterrows():
        if not has_coordinates(clinic):
            continue
        point = [float(clinic["lat"]), float(clinic["lon"])]
        points.append(point)
        clinic_id = str(clinic["clinic_id"])
        selected = clinic_id == selected_clinic_id
        marker = folium.Marker(
            location=point,
            tooltip=_map_text(clinic_tooltip(clinic)),
            icon=folium.DivIcon(
                html=f'<div class="mm-pin{" sel" if selected else ""}"></div>',
                icon_size=(36, 36) if selected else (26, 26),
                icon_anchor=(18, 18) if selected else (13, 13),
            ),
            z_index_offset=1000 if selected else 0,
        )
        if selected:
            # Keep the selected marker outside the cluster so it is always visible.
            marker.add_to(selected_group)
        else:
            marker.add_to(cluster)

    route_bounds = []
    selected_result = results.get(selected_clinic_id) if selected_clinic_id is not None else None
    if selected_result is not None and selected_result.route_geometry:
        route_layer = add_geojson_layer(
            clinic_map, "Selected clinic route", [selected_result.route_geometry], ROUTE_COLOR, weight=5,
        )
        if route_layer is not None:
            legend["Selected clinic route"] = ROUTE_COLOR
            route_bounds = route_layer.get_bounds()
    if points:
        if show_heatmap:
            HeatMap(points, radius=22, blur=15, max_zoom=15).add_to(heat_group)
            heat_group.add_to(clinic_map)
        clinic_group.add_to(clinic_map)
        selected_group.add_to(clinic_map)
        legend["Clinic"] = CLINIC_RED
        legend["Selected clinic"] = CLINIC_RED_DARK
    if origin is not None:
        user_layer = folium.FeatureGroup(name="Your location").add_to(clinic_map)
        folium.CircleMarker(
            origin, radius=10, color=ORIGIN_COLOR, weight=4, fill=True,
            fill_color="#E5EFFB", fill_opacity=1, tooltip="Your location",
        ).add_to(user_layer)
        legend["Your location"] = ORIGIN_COLOR
        points.append(list(origin))
    points.extend(route_bounds)
    if points:
        clinic_map.fit_bounds(points, max_zoom=14, padding=(35, 35))
    if legend:
        folium.LayerControl().add_to(clinic_map)
        add_map_legend(clinic_map, legend)
    return clinic_map


def add_map_legend(map_object: folium.Map, entries: dict[str, str]) -> None:
    rows = []
    for label, value in entries.items():
        if value.startswith("#"):
            rows.append(
                f"<div><span style='color:{value};margin-right:6px'>●</span>{escape(label)}</div>"
            )
        else:
            rows.append(f"<div><strong>{escape(value)}</strong></div>")
    map_object.get_root().html.add_child(folium.Element(
        "<details style='position:fixed;bottom:26px;left:12px;z-index:999;background:white;"
        "border:1px solid #E8DFFC;border-radius:10px;padding:6px 10px;color:#29364D;opacity:.96;"
        "max-width:42%;font:11.5px Segoe UI,Arial,sans-serif'>"
        "<summary style='cursor:pointer;font-weight:700;color:#403568'>Map legend</summary>"
        "<div style='max-height:180px;overflow:auto;margin-top:4px'>" + "".join(rows) + "</div></details>"
    ))


def supplied_geojson(relative_path: str) -> list[object]:
    """Read optional, local map output from the project team."""
    try:
        return [json.loads((PROJECT_ROOT / relative_path).read_text(encoding="utf-8-sig"))]
    except (OSError, ValueError):
        return []


def _valid_coordinates(coordinates: object, depth: int) -> bool:
    if not isinstance(coordinates, list) or not coordinates:
        return False
    if depth:
        return all(_valid_coordinates(item, depth - 1) for item in coordinates)
    return len(coordinates) >= 2 and all(
        type(value) in (int, float) and isfinite(value) for value in coordinates
    )


def _valid_geojson(data: object) -> bool:
    if not isinstance(data, dict):
        return False
    kind = data.get("type")
    if kind == "Feature":
        return _valid_geojson(data.get("geometry"))
    if kind in ("FeatureCollection", "GeometryCollection"):
        children = data.get("features" if kind == "FeatureCollection" else "geometries")
        return isinstance(children, list) and bool(children) and all(map(_valid_geojson, children))
    return isinstance(kind, str) and kind in GEOMETRY_DEPTHS and _valid_coordinates(
        data.get("coordinates"), GEOMETRY_DEPTHS[kind],
    )


def add_geojson_layer(
    map_object: folium.Map,
    name: str,
    items: list[object],
    color: str,
    *,
    show: bool = True,
    weight: int = 3,
) -> folium.FeatureGroup | None:
    """Display supplied GeoJSON with a separate layer control for each dataset."""
    layer = folium.FeatureGroup(name=name, show=show)
    for item in items:
        try:
            data = json.loads(item) if isinstance(item, str) else item
            if not _valid_geojson(data):
                continue
            geometry = folium.GeoJson(
                data,
                marker=folium.CircleMarker(radius=6, color=color, fill=True),
                style_function=lambda feature: {
                    "color": color, "fillColor": color, "weight": weight, "fillOpacity": 0.18,
                },
            ).add_to(layer)
            tooltip = MacroElement()
            tooltip._template = FEATURE_TOOLTIP
            tooltip.add_to(geometry)
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            continue
    if not layer._children:
        return None
    return layer.add_to(map_object)


def add_accessibility_layers(
    map_object: folium.Map, results: pd.DataFrame | None, *, show: bool = True,
) -> dict[str, str]:
    legend = {}
    for label, filename, field, color in ACCESSIBILITY_LAYERS:
        items = supplied_geojson(f"outputs/{filename}.geojson")
        if not items and filename == "travel_time_zones":
            items = _team_travel_zones()
            if items:
                label = "Simulated travel-time zones (approximate)"
        if results is not None and field in results:
            items.extend(results[field].dropna().tolist())
        if add_geojson_layer(map_object, label, items, color, show=show) is not None:
            legend[label] = color
    return legend


def _team_travel_zones() -> list[object]:
    source = supplied_geojson(f"{STUDENT_RESULTS}/accessibility_zones.json")
    if not source or not isinstance(source[0], dict):
        return []
    features = []
    for scenario, points in source[0].items():
        if not isinstance(points, list) or len(points) < 3 or not _valid_coordinates(points, 1):
            continue
        ring = [[point[1], point[0]] for point in points]
        if ring[0] != ring[-1]:
            ring.append(ring[0])
        features.append({
            "type": "Feature", "properties": {"name": scenario},
            "geometry": {"type": "Polygon", "coordinates": [ring]},
        })
    return features


def add_environment_layers(map_object: folium.Map, *, show: bool = True) -> dict[str, str]:
    legend = {}
    for label, path, color in ENVIRONMENT_LAYERS:
        items = supplied_geojson(path)
        if not items:
            observations = load_csv(path.replace(".geojson", ".csv"))
            if observations is not None and {"latitude", "longitude"}.issubset(observations.columns):
                fields = ["time", "temperature", "wind_speed", "air_quality_value", "pm2_5", "pm10"]
                for row in observations.dropna(subset=["latitude", "longitude"]).drop_duplicates(
                    subset=["latitude", "longitude"], keep="last",
                ).to_dict("records"):
                    properties = {field: row[field] for field in fields if field in row and pd.notna(row[field])}
                    items.append({
                        "type": "Feature", "properties": properties,
                        "geometry": {"type": "Point", "coordinates": [row["longitude"], row["latitude"]]},
                    })
        if add_geojson_layer(map_object, label, items, color, show=show) is not None:
            legend[label] = color
    return legend
