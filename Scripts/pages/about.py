import streamlit as st


TEAM = ["Ayham", "Aya", "Yaqeen", "Nahida"]


def render() -> None:
    st.title("About Us")
    st.caption("The team and the academic context behind MEDMAP IRAQ.")

    st.markdown(
        """
        <div class="project-note">
            MEDMAP IRAQ is an academic GIS project on the geography of clinic services,
            healthcare accessibility, patient flow and environmental conditions in Baghdad.
            It brings clinic records, road-network travel times and simulated patient flow
            into one place so that gaps in service can be seen and compared.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    team, supervisor, institution = st.columns(3)
    with team, st.container(border=True, height=285):
        st.markdown(":material/groups:")
        st.markdown("#### Prepared by")
        st.markdown("  \n".join(TEAM))
    with supervisor, st.container(border=True, height=285):
        st.markdown(":material/school:")
        st.markdown("#### Supervisor")
        st.markdown("Dr. Nizar")
    with institution, st.container(border=True, height=285):
        st.markdown(":material/account_balance:")
        st.markdown("#### Institution")
        st.markdown("University of Baghdad  \nCollege of Excellence  \nApplied Information Systems")
