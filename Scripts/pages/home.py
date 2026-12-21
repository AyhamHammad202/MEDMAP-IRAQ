import streamlit as st

from components.cards import render_feature_cards
from components.map_components import has_coordinates
from utils.data_loader import load_display_clinics


def render() -> None:
    st.markdown(
        """
        <div class="hero">
            <div class="eyebrow">MEDMAP IRAQ · BAGHDAD</div>
            <h1>Mapping healthcare across Baghdad</h1>
            <p>Explore medical clinics, review the project team's healthcare accessibility
            findings, and compare simulated patient flow.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.subheader("Clinic inventory")
    try:
        clinics = load_display_clinics()
    except ValueError as error:
        st.error(str(error))
    else:
        if clinics.empty:
            st.info("Clinic inventory is awaiting the team's dataset.")
        else:
            if clinics["is_demonstration"].any():
                st.warning("DEMO DATA · The clinic inventory uses demonstration records.")
            mapped = sum(has_coordinates(row) for _, row in clinics.iterrows())
            specialties = clinics.loc[clinics["specialty"] != "Other", "specialty"].nunique()
            districts = clinics.loc[clinics["district"] != "Unknown district", "district"].nunique()
            metrics = [("Clinic records", len(clinics)), ("Mapped clinics", mapped), ("Reported specialties", specialties)]
            if districts:
                metrics.append(("Reported districts", districts))
            for column, (label, value) in zip(st.columns(len(metrics)), metrics):
                column.metric(label, value, border=True)

    st.subheader("Explore the dashboard")
    render_feature_cards()

    st.subheader("About the project")
    st.markdown(
        """
        <div class="project-note">
            MEDMAP IRAQ is an academic GIS project on the geography of clinic services,
            healthcare accessibility, patient flow and environmental conditions in Baghdad.
            <br><strong>Prepared by</strong> Ayham, Aya, Yaqeen, and Nahida
            <br><strong>Supervisor</strong> Dr. Nizar
        </div>
        """,
        unsafe_allow_html=True,
    )

