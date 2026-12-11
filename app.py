import streamlit as st
import pandas as pd
from backend import load_data, prepare_data, get_kpis, dashboard_charts, eda_charts

st.set_page_config(page_title="Pulse | Doctor Analytics", page_icon="✦", layout="wide")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root { --bg:#070B14; --panel:#101827; --cyan:#00F5D4; --pink:#F15BB5; --purple:#9B5DE5; }
.stApp { background: radial-gradient(circle at 12% 0%, #17213a 0, #070B14 38%, #05070d 100%); color:#edf4ff; font-family:Inter,sans-serif; }
[data-testid="stSidebar"] { background:#0b1220; border-right:1px solid #26334b; }
.block-container { padding-top:2rem; max-width:1500px; }
.hero { padding:26px 30px; border:1px solid #26334b; border-radius:22px; background:linear-gradient(115deg,rgba(0,245,212,.10),rgba(155,93,229,.13),rgba(241,91,181,.08)); box-shadow:0 0 35px rgba(0,245,212,.07); margin-bottom:22px; }
.hero h1 { font-size:2.1rem; font-weight:800; margin:0; letter-spacing:-1px; }
.hero p { color:#9eacc4; margin:.45rem 0 0 0; }
.kpi { background:linear-gradient(145deg,#121d2e,#0d1421); border:1px solid #273750; border-radius:17px; padding:17px 18px; min-height:112px; box-shadow:0 0 22px rgba(0,245,212,.035); }
.kpi-label { color:#8fa1bd; font-size:.78rem; text-transform:uppercase; letter-spacing:1.2px; }
.kpi-value { font-size:1.8rem; font-weight:800; margin-top:8px; color:#f2f7ff; }
.section-title { font-size:1.15rem; font-weight:750; padding:8px 0 12px; color:#eaf3ff; }
div[data-testid="stPlotlyChart"] { border:1px solid #24334a; border-radius:16px; padding:8px; background:rgba(13,20,33,.72); }
.stTabs [data-baseweb="tab"] { color:#aab8ce; }
.stTabs [aria-selected="true"] { color:#00F5D4 !important; }
.stButton>button { border:1px solid #00F5D4; color:#00F5D4; background:#0d1725; border-radius:10px; }
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)

@st.cache_data
def get_dataset():
    patients, doctors = load_data()
    return prepare_data(patients), doctors

try:
    df, doctors = get_dataset()
except Exception as exc:
    st.error(f"Could not load the database: {exc}")
    st.stop()

st.markdown("""
<div class="hero">
  <div style="color:#00F5D4;font-size:.76rem;font-weight:700;letter-spacing:2px;">HIMS · CLINICAL INTELLIGENCE</div>
  <h1>✦ PULSE <span style="color:#00F5D4">/</span> Doctor Analytics</h1>
  <p>Patient overview, doctor operations and exploratory data analysis — in one live workspace.</p>
</div>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## ✦ PULSE")
    st.caption("ANALYTICS CONTROL ROOM")
    page = st.radio("NAVIGATION", ["Overview", "Doctor directory", "EDA · Distributions", "EDA · Outliers"])
    st.divider()
    st.markdown("**Patient filters**")
    filtered = df.copy()
    if "department" in df:
        opts = sorted(df["department"].dropna().astype(str).unique())
        selected = st.multiselect("Department", opts, default=opts)
        if selected:
            filtered = filtered[filtered["department"].isin(selected)]
    if "gender" in df:
        opts = sorted(df["gender"].dropna().astype(str).unique())
        selected_gender = st.multiselect("Gender", opts, default=opts)
        if selected_gender:
            filtered = filtered[filtered["gender"].isin(selected_gender)]
    st.caption(f"Showing {len(filtered):,} of {len(df):,} patient records")
    if st.button("↻ Refresh data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

kpis = get_kpis(filtered, doctors)
if page == "Overview":
    st.markdown('<div class="section-title">LIVE SNAPSHOT</div>', unsafe_allow_html=True)
    items = list(kpis.items())
    for start in range(0, len(items), 4):
        cols = st.columns(4)
        for col, (label, value) in zip(cols, items[start:start+4]):
            col.markdown(f'<div class="kpi"><div class="kpi-label">{label}</div><div class="kpi-value">{value}</div></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-title">PATIENT & OPERATIONS VISUALS</div>', unsafe_allow_html=True)
    charts = dashboard_charts(filtered, doctors)
    preferred = [
        "Patients by Gender", "Patients by Department", "Department workload",
        "Patient registrations by month", "Patient registrations by day of month",
        "Patient distribution by state (map)", "Patient distribution by state",
        "Department & allergy sunburst", "Doctors by department"
    ]
    shown = set()
    for name in preferred:
        if name in charts:
            st.plotly_chart(charts[name], use_container_width=True, key=f"main_{name}")
            shown.add(name)
    remaining = [(n, f) for n, f in charts.items() if n not in shown]
    if remaining:
        st.markdown('<div class="section-title">ALL NOTEBOOK CATEGORY CHARTS</div>', unsafe_allow_html=True)
        cols = st.columns(2)
        for i, (name, fig) in enumerate(remaining):
            with cols[i % 2]:
                st.plotly_chart(fig, use_container_width=True, key=f"cat_{i}")
    st.caption("Charts are calculated from the selected patient subset. Patient-identifying fields are not displayed.")

elif page == "Doctor directory":
    st.markdown('<div class="section-title">DOCTOR DIRECTORY</div>', unsafe_allow_html=True)
    safe_doctors = doctors[["doctor_name", "department", "specialty", "room"]].copy()
    st.dataframe(safe_doctors, use_container_width=True, hide_index=True)
    st.markdown('<div class="section-title">DOCTOR COVERAGE</div>', unsafe_allow_html=True)
    charts = dashboard_charts(filtered, doctors)
    if "Doctors by department" in charts:
        st.plotly_chart(charts["Doctors by department"], use_container_width=True)

elif page == "EDA · Distributions":
    st.markdown('<div class="section-title">EXPLORATORY DATA ANALYSIS / DISTRIBUTIONS</div>', unsafe_allow_html=True)
    st.caption("Histograms show numeric distributions; category bars show frequency. Use the filters in the sidebar to explore a subset.")
    eda, outliers = eda_charts(filtered)
    st.markdown("#### Numeric distributions")
    if eda["numeric"]:
        cols = st.columns(2)
        for i, (name, fig) in enumerate(eda["numeric"].items()):
            with cols[i % 2]:
                st.markdown(f"**{name}**")
                st.plotly_chart(fig, use_container_width=True, key=f"num_{i}")
    else:
        st.info("No numeric columns available for distribution charts.")
    st.markdown("#### Categorical distributions")
    for name, fig in eda["categorical"].items():
        with st.expander(name.replace("_", " ").title(), expanded=False):
            st.plotly_chart(fig, use_container_width=True, key=f"eda_cat_{name}")

elif page == "EDA · Outliers":
    st.markdown('<div class="section-title">EXPLORATORY DATA ANALYSIS / OUTLIER DETECTION</div>', unsafe_allow_html=True)
    st.markdown("#### IQR method")
    st.write("Potential outliers are values below Q1 − 1.5 × IQR or above Q3 + 1.5 × IQR. Review these as investigation flags, not automatic errors.")
    eda, outliers = eda_charts(filtered)
    if not outliers.empty:
        st.dataframe(outliers, use_container_width=True, hide_index=True)
        st.markdown("#### Boxplots")
        box_items = [(n, f) for n, f in eda["numeric"].items() if "boxplot" in n]
        cols = st.columns(2)
        for i, (name, fig) in enumerate(box_items):
            with cols[i % 2]:
                st.markdown(f"**{name}**")
                st.plotly_chart(fig, use_container_width=True, key=f"out_{i}")
    else:
        st.info("Not enough numeric observations to calculate IQR outliers.")

st.divider()
st.caption("PULSE Analytics · Built with Streamlit + Plotly · Aggregated analytics only")
