import streamlit as st
from components.layout import heading
from components.sidebar import navigate


def render():
    heading("University of Baghdad", "Project guide", "MEDMAP IRAQ maps clinics in Baghdad and models how people reach them.")
    for title, body, page, cta in [
        ("Find a clinic", "Pick a district and specialty together, or switch to اسم العيادة to search by clinic name. Open a result for directions. Confirm opening hours with the clinic before travelling.", "Clinic Map", "Find clinics"),
        ("Read the travel map", "Points represent population samples. High access means a modeled trip of 15 minutes or less. Moderate access means over 15 and up to 30 minutes. A missing route indicates a gap in the road model. It does not prove there is no clinic nearby.", "Accessibility", "View travel times"),
        ("Test changes in demand", "Start with a normal day, then try peak demand or a dust storm. Waiting times and patient volumes are simulations, not live queue estimates.", "Scenario", "Try a scenario"),
    ]:
        with st.container(border=True):
            st.subheader(title, anchor=False)
            st.write(body)
            st.button(cta, on_click=navigate, args=(page,), icon=":material/arrow_forward:")
    st.subheader("Project team")
    st.write("Ayham, Aya, Yaqeen and Nahida · Supervised by Dr. Nizar")
    st.caption("University of Baghdad · College of Excellence · Applied Information Systems")
    st.caption("Map and road data © OpenStreetMap contributors. Directions use OSRM and Google Maps. Weather observations are archived.")
