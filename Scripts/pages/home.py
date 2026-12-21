from html import escape

import streamlit as st
from components.sidebar import navigate
from utils.data_loader import load_csv, load_display_clinics


def _open_map(search):
    st.session_state.map_search = search
    navigate("Clinic Map")


def _finder(clinics):
    with st.container(key="hero"):
        st.html("""<div class="eyebrow"><span></span> MEDMAP IRAQ &nbsp; / &nbsp; BAGHDAD</div>
        <h1 class="atlas-title">Find a clinic in Baghdad</h1>
        <p class="intro" dir="rtl" lang="ar">اختر المنطقة والاختصاص أو ابحث باسم العيادة</p>""")
        with st.container(key="searchbox"):
            method = st.segmented_control("Search method", ["المنطقة والاختصاص", "اسم العيادة"],
                                          default="المنطقة والاختصاص", label_visibility="collapsed")
            if method == "اسم العيادة":
                names = {}
                for row in clinics.sort_values("name").itertuples():
                    label = f"{row.name} · {row.district}"
                    if label in names:
                        label += f" · {row.clinic_id}"
                    names[label] = ("clinic", str(row.clinic_id))
                choice = st.selectbox("Clinic name", list(names), index=None,
                                      placeholder="اكتب اسم العيادة", label_visibility="collapsed")
                search = names.get(choice)
                count = 1 if search else len(clinics)
            else:
                a, b = st.columns(2)
                district = a.selectbox("District  ·  المنطقة", sorted(clinics.district.unique()), index=None,
                                       placeholder="كل المناطق", key="home_district")
                subset = clinics if not district else clinics[clinics.district == district]
                options = sorted(set(subset.specialty) - {"Other"})
                specialty = b.selectbox("Specialty  ·  الاختصاص", options, index=None,
                                        placeholder="كل الاختصاصات", key="home_specialty_" + str(district))
                count = int((subset.specialty == specialty).sum()) if specialty else len(subset)
                search = ("filters", district, specialty)
            st.button(f"عرض النتائج على الخريطة  ·  {count:,}" if count > 1 else "عرض العيادة على الخريطة",
                      icon=":material/map:", type="primary", width="stretch", on_click=_open_map, args=(search,))
    st.caption(f"Search covers {len(clinics):,} clinics. {int((clinics.specialty == 'Other').sum()):,} have no listed specialty. Choose all specialties to include them.")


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
        st.button("Compare two districts", icon=":material/bar_chart:", on_click=navigate, args=("Data Analysis",), width="stretch")
    with right, st.container(key="access_panel", border=True):
        st.subheader("Access to care", anchor=False)
        st.caption("Estimated share of residents by travel time")
        frame = load_csv("outputs/accessibility_results.csv")
        if frame is not None and not frame.empty:
            shares = frame.groupby("zone").estimated_population.sum()
            shares = shares / shares.sum() * 100
            levels = [("High Accessibility", "Up to 15 min", "#008478"), ("Moderate Accessibility", "Over 15 to 30 min", "#d88b22"), ("Unreachable", "No route found", "#bc4763")]
            start = 0
            arcs, labels = [], []
            for key, title, color in levels:
                part = shares.get(key, 0)
                arcs.append(f"{color} {start}% {start + part}%")
                labels.append(f'<div><i style="background:{color}"></i>{title}<b>{part:.1f}%</b></div>')
                start += part
            st.html(f"""<div class="coverage"><div class="ring" aria-hidden="true" style="background:conic-gradient({','.join(arcs)})"><div><b>{shares.get('High Accessibility',0):.1f}%</b>≤ 15 min</div></div>
            <div class="ringlabels">{''.join(labels)}</div></div>""")
        st.button("Explore travel times", icon=":material/route:", on_click=navigate, args=("Accessibility",), width="stretch")


def render():
    clinics = load_display_clinics().dropna(subset=["lat","lon"])
    if clinics.empty:
        st.info("No clinic locations are available.")
        return
    if clinics.is_demonstration.any():
        st.warning("The inventory includes demonstration records.")
    _finder(clinics)
    with st.container(key="shortcuts", horizontal=True, vertical_alignment="center"):
        st.html('<span class="direct">Quick picks</span>')
        for name in clinics.district.value_counts().head(4).index:
            st.button(name, key="go_" + name, on_click=_open_map, args=(("district",name),))
    _overview(clinics)
    with st.container(key="analysis_links"):
        a,b = st.columns(2)
        a.button("Compare patient flow", icon=":material/monitor_heart:", width="stretch", on_click=navigate, args=("Patient Flow",))
        b.button("Try a traffic scenario", icon=":material/tune:", width="stretch", on_click=navigate, args=("Scenario",))
    st.caption("University of Baghdad  ·  College of Excellence  ·  Academic GIS project  ·  Road data © OpenStreetMap contributors")
