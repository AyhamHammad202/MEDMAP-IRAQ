import streamlit as st

from components.charts import grouped_bar
from utils.data_loader import load_csv


def render():
    from components.layout import heading
    heading("Simulation", "Patient flow", "Choose a test to see how many visits were completed and how long patients waited.")
    frame = load_csv("outputs/simulation_results.csv")
    if frame is None or frame.empty:
        st.info("No simulation records are available.")
        return
    a, b = st.columns([1,2])
    test = a.selectbox("Simulation", frame.test.unique(), format_func=lambda s:s.replace("_"," ").title())
    frame = frame.loc[frame.test == test].copy()
    names = dict(zip(frame.name + " · " + frame.district + " · " + frame.clinic_id, frame.clinic_id))
    clinic = names.get(b.selectbox("Clinic", ["All clinics in this test",*names]))
    if clinic is not None:
        frame = frame.loc[frame.clinic_id == clinic]
    arrived = frame.simulated_arrivals.sum()
    completed = frame.simulated_completions.sum()
    avg = frame.simulated_waiting_time.mean()
    if arrived:
        rate = completed/arrived
        st.html(f"""<div class="story">
        <strong>{completed:,} of {arrived:,} visits completed</strong>
        <div class="story-track"><i style="width:{min(rate*100,100):.2f}%"></i></div>
        <div class="track-label"><b>{rate:.1%} completed</b><span>{arrived-completed:,} incomplete at the end of the simulation</span></div>
        </div>""")
    with st.container(key="kpis"):
        cols = st.columns(3 if len(frame)>1 else 1)
        cols[0].metric("Mean wait", f"{avg:.1f} min", help="Each clinic has equal weight.")
    if len(frame)>1:
        cols[1].metric("Shortest wait", f"{frame.simulated_waiting_time.min():.1f} min")
        cols[2].metric("Longest wait", f"{frame.simulated_waiting_time.max():.1f} min")
    st.caption(f"{len(frame)} clinics selected. Each clinic has equal weight in the mean wait." if len(frame)>1 else "One clinic selected.")
    if len(frame)>1:
        st.subheader("Arrivals and completed visits")
    else:
        st.subheader("Selected clinic")
    sort = st.radio("Rank by", ["Most arrivals","Longest wait"], horizontal=True) if len(frame)>1 else "Most arrivals"
    field = "simulated_arrivals" if sort == "Most arrivals" else "simulated_waiting_time"
    top = frame.nlargest(10, field).iloc[::-1].copy()
    top["label"] = top.name.str.slice(0,24) + " · " + top.clinic_id.str[-4:]
    if len(frame)>10:
        st.caption("Showing 10 of " + str(len(frame)) + " clinics. The full selection is in the table below.")
    chart = grouped_bar(top, "label", {"simulated_arrivals":"Arrivals","simulated_completions":"Completed"}, "", horizontal=True, colors=["#9fc2d1","#00776f"])
    chart.update_layout(height=max(240,len(top)*46+104),margin=dict(t=15,b=45,l=8,r=16),legend=dict(y=-0.12),yaxis=dict(automargin=True))
    chart.update_traces(customdata=top.name,hovertemplate="%{customdata}<br>%{x:,}<extra>%{fullData.name}</extra>")
    st.plotly_chart(chart,width="stretch",theme=None)
    st.subheader("Clinic results")
    table = frame.sort_values(field, ascending=False)[["name","district","simulated_arrivals","simulated_completions","simulated_waiting_time","travel_time_min","clinic_id"]].copy()
    table.columns = ["Clinic","District","Arrivals","Completed","Wait (min)","Travel (min)","ID"]
    st.dataframe(table,hide_index=True,width="stretch")
    st.download_button("Download selected records",frame.to_csv(index=False).encode("utf-8-sig"),"patient_flow.csv","text/csv",icon=":material/download:")
