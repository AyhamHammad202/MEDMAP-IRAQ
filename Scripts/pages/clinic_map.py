from math import isfinite

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from streamlit_folium import st_folium

from components.clinic_card import CARD_CSS, clinic_card_html
from components.fast_map import fast_map_html
from components.map_components import build_clinic_map, build_district_map, clinic_specialty, clinic_tooltip, has_coordinates
from utils.clinic_results import load_clinic_results
from utils.clinic_analysis import load_clinic_analysis
from utils.configuration import BAGHDAD_CENTER
from utils.data_loader import CLINIC_DATA_PATH, load_csv, load_display_clinics


_locate_button = st.components.v2.component(
    "medmap_current_location",
    html='<button type="button">Use my current location</button><span role="status"></span>',
    css="button { cursor: pointer; } span { margin-inline-start: 0.5em; }",
    js='''
    export default function({parentElement, setTriggerValue}) {
        const button = parentElement.querySelector("button");
        const status = parentElement.querySelector("span");
        button.onclick = () => {
            const finish = (result) => {
                status.textContent = "";
                button.disabled = false;
                setTriggerValue("location", result);
            };
            if (!navigator.geolocation) {
                finish({error: "Location requires HTTPS or localhost. You can enter coordinates manually."});
                return;
            }
            button.disabled = true;
            status.textContent = "Finding your location?";
            navigator.geolocation.getCurrentPosition(
                ({coords}) => finish({
                    latitude: coords.latitude,
                    longitude: coords.longitude,
                    accuracy: coords.accuracy,
                }),
                (error) => finish({error: ({
                    1: "Location access was denied. Allow it in your browser or enter coordinates manually.",
                    2: "The device could not determine your location.",
                    3: "The location request timed out. Try again or enter coordinates manually.",
                })[error.code] || "The location request failed."}),
                {enableHighAccuracy: true, maximumAge: 0, timeout: 15000},
            );
        };
    }
    ''',
)


def _apply_browser_location(location: dict) -> None:
    _clear_origin()
    if location.get("error"):
        st.session_state.clinic_map_location_error = location["error"]
        return
    lat, lon, accuracy = (location.get(field) for field in ("latitude", "longitude", "accuracy"))
    if not all(isinstance(value, (float, int)) and isfinite(value) for value in (lat, lon, accuracy)):
        return
    if -90 <= lat <= 90 and -180 <= lon <= 180 and accuracy >= 0:
        st.session_state.clinic_map_origin = (lat, lon)
        st.session_state.clinic_map_accuracy = accuracy


def _select_marker(marker_ids: dict[str, str]) -> None:
    event = st.session_state.get("clinic_map") or {}
    clinic_id = marker_ids.get(event.get("last_object_clicked_tooltip"))
    if clinic_id is not None:
        st.session_state.map_selected_clinic = clinic_id


def _select_district(marker_ids: dict[str, str]) -> None:
    event = st.session_state.get("district_map") or {}
    district = marker_ids.get(event.get("last_object_clicked_tooltip"))
    if district is not None:
        st.session_state.map_district = district
        _clear_selection()


def _show_all_districts() -> None:
    st.session_state.map_district = None
    _clear_selection()


def _clear_selection() -> None:
    st.session_state.map_selected_clinic = None


def _clear_origin() -> None:
    st.session_state.clinic_map_origin = None
    st.session_state.clinic_map_accuracy = None
    st.session_state.clinic_map_location_error = None


def _location_controls() -> tuple[float, float] | None:
    with st.expander("Your location"):
        result = _locate_button(key="clinic_browser_location", on_location_change=lambda: None)
        if result.location:
            _apply_browser_location(result.location)

        origin = st.session_state.get("clinic_map_origin")
        with st.form("clinic_map_location"):
            st.caption("Or enter coordinates manually.")
            default_lat, default_lon = origin or BAGHDAD_CENTER
            lat_col, lon_col = st.columns(2)
            lat = lat_col.number_input("Latitude", -90.0, 90.0, default_lat, format="%.6f")
            lon = lon_col.number_input("Longitude", -180.0, 180.0, default_lon, format="%.6f")
            if st.form_submit_button("Use entered coordinates"):
                _clear_origin()
                origin = (lat, lon)
                st.session_state.clinic_map_origin = origin

        error = st.session_state.get("clinic_map_location_error")
        if error:
            st.warning(error)
        if origin is not None:
            accuracy = st.session_state.get("clinic_map_accuracy")
            source = "Device location" if accuracy is not None else "Manually entered location"
            st.caption(f"{source} ? {origin[0]:.6f}, {origin[1]:.6f}")
            if accuracy is not None:
                st.caption(f"Estimated accuracy: ?{accuracy:,.0f} m")
            st.button("Clear my location", on_click=_clear_origin)
    return origin

def render() -> None:
    if st.toggle("Advanced view (districts, heatmap, layers)"):
        _render_advanced()
        return
    try:
        html = fast_map_html()
    except (OSError, ValueError) as error:
        st.error(f"Unable to load the clinic map: {error}")
        return
    # st.iframe replaces components.html in newer Streamlit releases.
    if hasattr(st, "iframe"):
        st.iframe(html, height=820)
    else:
        components.html(html, height=820)


def _render_advanced() -> None:
    st.title("Medical Clinics in Baghdad")
    st.caption("Click a district on the map to open its clinics, or search for a clinic by name.")
    try:
        clinics = load_display_clinics()
    except ValueError as error:
        st.error(str(error))
        return
    if clinics.empty:
        st.info(f"Clinic data is unavailable. Add the team's clinic inventory to {CLINIC_DATA_PATH}.")
        return
    if clinics["is_demonstration"].any():
        st.warning("DEMO DATA · The clinics and their locations are illustrative.")
    else:
        st.caption("Clinic inventory supplied by Student 1 · Waiting times shown from simulations.")

    origin = _location_controls()

    search_col, specialty_col = st.columns([1, 1])
    name_query = search_col.text_input("Search clinic by name", placeholder="Enter a clinic name")
    specialties = sorted(clinics["specialty"].unique())
    selected_specialties = specialty_col.multiselect(
        "Medical specialties", specialties, placeholder="All specialties", format_func=clinic_specialty,
    )
    filtered = clinics
    if selected_specialties:
        filtered = filtered[filtered["specialty"].isin(selected_specialties)]
    if name_query.strip():
        filtered = filtered[filtered["name"].str.contains(name_query.strip(), case=False, regex=False)]
    districts = sorted(clinics["district"].unique())
    district_col, back_col = st.columns([3, 1], vertical_alignment="bottom")
    district = district_col.selectbox(
        "District", [None, *districts], key="map_district", on_change=_clear_selection,
        format_func=lambda value: value if value is not None else "All districts",
    )
    if district is not None:
        back_col.button("Back to all districts", on_click=_show_all_districts)
        filtered = filtered.loc[filtered["district"] == district]

    if filtered.empty:
        _clear_selection()
        st.info("No clinics match your filters.")
        return

    if district is None and not name_query.strip():
        district_map, marker_ids = build_district_map(filtered, origin)
        st.caption(f"{len(marker_ids)} districts with mapped clinics. Click a numbered marker to open that district.")
        st_folium(
            district_map, height=620, use_container_width=True, key="district_map",
            returned_objects=["last_object_clicked_tooltip"],
            on_change=lambda: _select_district(marker_ids),
        )
        return

    clinic_names = {
        row.clinic_id: f"{row.name} · {row.district} ({row.clinic_id})"
        for row in filtered.itertuples(index=False)
    }
    if st.session_state.get("map_selected_clinic") not in clinic_names:
        _clear_selection()
    selection_col, heat_col, clear_col = st.columns([2, 1, 1], vertical_alignment="bottom")
    selected = selection_col.selectbox(
        "Selected clinic", [None, *clinic_names],
        format_func=lambda clinic_id: clinic_names.get(clinic_id, "Choose a clinic"),
        key="map_selected_clinic",
    )
    show_heatmap = heat_col.toggle("Clinic density heatmap")
    clear_col.button("Clear selection", on_click=_clear_selection, disabled=selected is None)

    marker_ids = {
        clinic_tooltip(row): row["clinic_id"]
        for _, row in filtered.iterrows() if has_coordinates(row)
    }
    results = load_clinic_results(origin)
    selected_result = results.get(selected) if selected is not None else None
    st.caption(f"{len(filtered)} matching clinics · {len(marker_ids)} with mapped locations")
    map_column, details_column = st.columns([5, 3])
    with map_column:
        st_folium(
            build_clinic_map(
                filtered, selected, show_heatmap, origin=origin, results=results,
                accessibility=load_csv("outputs/accessibility_results.csv"),
            ),
            height=680,
            use_container_width=True, key="clinic_map",
            returned_objects=["last_object_clicked_tooltip"],
            on_change=lambda: _select_marker(marker_ids),
        )
    with details_column:
        if selected is None:
            with st.container(border=True):
                st.subheader("Clinic details")
                st.info("Select a marker on the map or choose a clinic from the list to see its information and analysis.")
            return
        analysis = load_clinic_analysis()
        row = filtered.loc[filtered["clinic_id"] == selected].iloc[0]
        st.markdown(
            f"<style>{CARD_CSS}</style>" + clinic_card_html(row, analysis.loc[selected] if selected in analysis.index else None, selected_result),
            unsafe_allow_html=True,
        )
        if not has_coordinates(row):
            st.info("Coordinates are unavailable for this clinic.")
        if row["address"] != "Address unavailable":
            st.caption(f"Address: {row['address']}")
        if selected_result is None or selected_result.travel_minutes is None:
            st.caption("Travel time is awaiting a supplied route for this clinic and origin." if origin is not None
                       else "Travel time is awaiting Student 3's routing results.")
        if selected_result is None or selected_result.waiting_minutes is None:
            st.caption("Waiting time is awaiting Student 3's simulated results.")
