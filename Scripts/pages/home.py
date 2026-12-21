from html import escape

import streamlit as st
from components.sidebar import navigate
from components.layout import open_district
from utils.data_loader import load_csv, load_display_clinics


def _open_map(choices):
    st.session_state.map_search = choices.get(st.session_state.get("finder"))
    navigate("Clinic Map")


def _overview(clinics):
    totals = clinics.district.value_counts()
    specs = clinics.loc[clinics.specialty != "Other", "specialty"].nunique()
    stats = [(len(clinics), "Mapped clinics"), (len(totals), "Districts"), (specs, "Specialties")]
    st.html('<div class="facts">' + ''.join(
        f'<div><strong>{n:,}</strong><span>{title}</span></div>' for n, title in stats) + '</div>')
    left, right = st.columns([1.1, 1], gap="medium")
    with left, st.container(key="district_panel", border=True):
        st.subheader("Clinics by district", anchor=False)
        st.caption("Top five districts by number of mapped clinics")
        bars = ''.join(
            f'<div class="rank"><b dir="auto">{escape(name)}</b><div><i style="width:{value/totals.max()*100:.2f}%"></i></div><strong>{value}</strong></div>'
            for name, value in totals.head(5).items())
        st.html('<div class="ranks">' + bars + '</div>')
        st.button("Compare all districts", icon=":material/bar_chart:", on_click=navigate, args=("Data Analysis",), width="stretch")
    with right, st.container(key="access_panel", border=True):
        st.subheader("Access to care", anchor=False)
        st.caption("Estimated population by road network access")
        frame = load_csv("outputs/accessibility_results.csv")
        if frame is not None and not frame.empty:
            shares = frame.groupby("zone").estimated_population.sum()
            shares = shares / shares.sum() * 100
            levels = [("High Accessibility", "High access", "#008478"), ("Moderate Accessibility", "Moderate access", "#d88b22"), ("Unreachable", "No route found", "#bc4763")]
            start = 0
            arcs, labels = [], []
            for key, title, color in levels:
                part = shares.get(key, 0)
                arcs.append(f"{color} {start}% {start + part}%")
                labels.append(f'<div><i style="background:{color}"></i>{title}<b>{part:.1f}%</b></div>')
                start += part
            st.html(f"""<div class="coverage"><div class="ring" aria-hidden="true" style="background:conic-gradient({','.join(arcs)})"><div><b>{shares.get('High Accessibility',0):.0f}%</b>High access</div></div>
            <div class="ringlabels">{''.join(labels)}</div></div>""")
        st.button("Explore travel times", icon=":material/route:", on_click=navigate, args=("Accessibility",), width="stretch")


def render():
    clinics = load_display_clinics().dropna(subset=["lat","lon"])
    if clinics.empty:
        st.info("No clinic locations are available.")
        return
    if clinics.is_demonstration.any():
        st.warning("The inventory includes demonstration records.")
    choices = {}
    for key, col, title in [("district","district","District"), ("spec","specialty","Specialty")]:
        for value in sorted(clinics[col].dropna().unique()):
            if value and value != "Other":
                choices[f"{value}  ·  {title}"] = (key,value)
    for row in clinics.sort_values("name").itertuples():
        label = f"{row.name}  ·  {row.district}"
        if label in choices:
            label += f"  ·  {row.clinic_id}"
        choices[label] = ("clinic", str(row.clinic_id))
    with st.container(key="hero"):
        st.html("""<div class="eyebrow"><span></span> Baghdad &nbsp; / &nbsp; Iraq</div>
        <h1 class="atlas-title">Find a clinic in Baghdad</h1>
        <p class="intro"><span dir="rtl" lang="ar">ابحث عن عيادة بالاسم أو المنطقة أو الاختصاص</span></p>""")
        with st.form("clinic_search", border=False):
            field, action = st.columns([3,1], vertical_alignment="bottom")
            field.selectbox("Clinic, district or specialty", list(choices), index=None,
                            placeholder="Clinic, district or specialty  ·  ابحث هنا", key="finder", label_visibility="collapsed")
            with action:
                st.form_submit_button("Open map", icon=":material/map:", type="primary", width="stretch",on_click=_open_map,args=(choices,))
    with st.container(key="shortcuts", horizontal=True, vertical_alignment="center"):
        st.html('<span class="direct">Explore a district</span>')
        for name in clinics.district.value_counts().head(4).index:
            st.button(name, key="go_" + name, on_click=open_district, args=(name,))
    _overview(clinics)
    with st.container(key="analysis_links"):
        a,b = st.columns(2)
        a.button("Compare patient flow", icon=":material/monitor_heart:", width="stretch", on_click=navigate, args=("Patient Flow",))
        b.button("Try a traffic scenario", icon=":material/tune:", width="stretch", on_click=navigate, args=("Scenario",))
    st.caption("University of Baghdad  ·  College of Excellence  ·  Academic GIS project  ·  Road data © OpenStreetMap contributors")
