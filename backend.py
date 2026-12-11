"""Data loading, cleaning, KPI calculations and Plotly chart builders."""
from pathlib import Path
import re
import sqlite3
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

DB_PATH = Path(__file__).resolve().parent / "hims.db"

NEON = ["#00F5D4", "#F15BB5", "#FEE440", "#9B5DE5", "#00BBF9", "#FB5607"]

def load_data(db_path=DB_PATH):
    """Load the patients and doctors tables from the supplied SQLite database."""
    db_path = Path(db_path)
    if not db_path.exists():
        raise FileNotFoundError(f"Database not found: {db_path}. Keep hims.db beside app.py.")
    with sqlite3.connect(db_path) as conn:
        patients = pd.read_sql_query('SELECT * FROM "patients"', conn)
        doctors = pd.read_sql_query(
            'SELECT doctor_id, doctor_name, department, specialty, room FROM "doctors"', conn
        )
    patients.columns = [c.strip() for c in patients.columns]
    doctors.columns = [c.strip() for c in doctors.columns]
    return patients, doctors

def _duration_days(value):
    if pd.isna(value):
        return None
    match = re.search(r"\d+", str(value))
    return int(match.group()) if match else None

def prepare_data(patients):
    df = patients.copy()
    for col in ["age"]:
        if col in df:
            df[col] = pd.to_numeric(df[col], errors="coerce")
    if "created_at" in df:
        df["created_at"] = pd.to_datetime(df["created_at"], errors="coerce")
    if "appointment_date" in df:
        df["appointment_date_parsed"] = pd.to_datetime(
            df["appointment_date"], dayfirst=True, errors="coerce"
        )
    if "symptom_duration" in df:
        df["symptom_duration_days"] = df["symptom_duration"].map(_duration_days)
    # Standardize display values without changing the source database.
    for col in df.select_dtypes(include="object").columns:
        df[col] = df[col].astype("string").str.strip()
    return df

def get_kpis(df, doctors):
    total = int(df["patient_id"].nunique()) if "patient_id" in df else len(df)
    avg_age = round(df["age"].mean(), 1) if "age" in df and df["age"].notna().any() else 0
    insured = df["has_insurance"].astype("string").str.lower().eq("yes").mean() * 100 if len(df) else 0
    return {
        "Patients": total,
        "Average age": avg_age,
        "Insured patients": f"{insured:.1f}%",
        "Insurance providers": int(df.loc[df["insurance_provider"].notna() & df["insurance_provider"].ne(""), "insurance_provider"].nunique()) if "insurance_provider" in df else 0,
        "Departments": int(df["department"].nunique()) if "department" in df else 0,
        "Doctors": int(doctors["doctor_id"].nunique()) if "doctor_id" in doctors else 0,
        "Avg. symptom duration": f"{df['symptom_duration_days'].mean():.1f} days" if "symptom_duration_days" in df and df["symptom_duration_days"].notna().any() else "N/A",
    }

def _theme(fig, title=None, height=360):
    fig.update_layout(
        title=title, height=height, template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(10,15,28,0.72)",
        font=dict(color="#EAF2FF", family="Inter, Arial"),
        margin=dict(l=18, r=18, t=55, b=25),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(gridcolor="rgba(255,255,255,.08)", zerolinecolor="rgba(255,255,255,.1)")
    fig.update_yaxes(gridcolor="rgba(255,255,255,.08)", zerolinecolor="rgba(255,255,255,.1)")
    return fig

def _count_chart(df, col, title=None, limit=18):
    if col not in df:
        return None
    s = df[col].fillna("Unknown").astype(str).replace("", "Unknown")
    counts = s.value_counts().head(limit).rename_axis(col).reset_index(name="patients")
    fig = px.bar(counts, x=col, y="patients", color=col, text="patients",
                 color_discrete_sequence=NEON)
    fig.update_traces(textposition="outside", marker_line_width=0)
    fig.update_layout(showlegend=False)
    return _theme(fig, title or f"Patients by {col.replace('_',' ').title()}")

def dashboard_charts(df, doctors):
    charts = {}
    categorical = [
        "gender", "marital_status", "area", "city", "state", "blood_group",
        "symptoms", "current_condition", "allergies", "previous_surgery", "department"
    ]
    for col in categorical:
        fig = _count_chart(df, col)
        if fig is not None:
            charts[f"Patients by {col.replace('_',' ').title()}"] = fig

    # Doctor roster and department workload are derived from the patients table.
    if {"department", "patient_id"}.issubset(df.columns):
        dept = df.groupby("department", dropna=False)["patient_id"].nunique().reset_index(name="patients")
        fig = px.bar(dept, x="department", y="patients", color="department",
                     text="patients", color_discrete_sequence=NEON)
        fig.update_traces(textposition="outside")
        fig.update_layout(showlegend=False)
        charts["Department workload"] = _theme(fig)

    if {"department", "allergies", "patient_id"}.issubset(df.columns):
        sun = df.copy()
        sun["department"] = sun["department"].fillna("Unknown")
        sun["allergies"] = sun["allergies"].fillna("Unknown")
        sun = sun.groupby(["department", "allergies"])["patient_id"].nunique().reset_index(name="patients")
        fig = px.sunburst(sun, path=["department", "allergies"], values="patients",
                          color="department", color_discrete_sequence=NEON)
        charts["Department & allergy sunburst"] = _theme(fig, height=470)

    if {"created_at", "patient_id"}.issubset(df.columns):
        dated = df.dropna(subset=["created_at"]).copy()
        if not dated.empty:
            monthly = dated.groupby(dated["created_at"].dt.to_period("M"))["patient_id"].nunique().reset_index()
            monthly["month"] = monthly["created_at"].astype(str)
            fig = px.line(monthly, x="month", y="patient_id", markers=True)
            fig.update_traces(line=dict(color=NEON[0], width=3), marker=dict(size=8))
            charts["Patient registrations by month"] = _theme(fig)
            daily = dated.groupby(dated["created_at"].dt.day)["patient_id"].nunique().reset_index(name="patients")
            fig = px.line(daily, x="created_at", y="patients", markers=True)
            fig.update_traces(line=dict(color=NEON[1], width=3), marker=dict(size=8))
            fig.update_xaxes(title="Day of month")
            charts["Patient registrations by day of month"] = _theme(fig)

    # The original notebook's India state chart depended on a remote GeoJSON.
    # Try that source, but keep a useful state distribution chart if offline.
    if "state" in df:
        state = df.groupby("state")["patient_id"].nunique().reset_index(name="patients")
        state["state"] = state["state"].fillna("Unknown")
        try:
            import requests
            geo = requests.get(
                "https://raw.githubusercontent.com/geohacker/india/master/state/india_state.geojson",
                timeout=4
            ).json()
            fig = px.choropleth(
                state, geojson=geo, locations="state",
                featureidkey="properties.NAME_1", color="patients",
                hover_name="state", color_continuous_scale=["#111827", "#00F5D4", "#F15BB5"]
            )
            fig.update_geos(fitbounds="locations", visible=False)
            charts["Patient distribution by state (map)"] = _theme(fig, height=480)
        except Exception:
            fig = px.bar(state.sort_values("patients", ascending=False), x="state", y="patients",
                         color="patients", color_continuous_scale=["#9B5DE5", "#00F5D4"], text="patients")
            charts["Patient distribution by state"] = _theme(fig)

    # Doctors table is intentionally limited to non-sensitive roster fields.
    if not doctors.empty:
        doc_dept = doctors.groupby("department").size().reset_index(name="doctors")
        fig = px.bar(doc_dept, x="department", y="doctors", color="department",
                     text="doctors", color_discrete_sequence=NEON)
        fig.update_layout(showlegend=False)
        charts["Doctors by department"] = _theme(fig)
    return charts

def eda_charts(df):
    """Distribution plots and boxplots for numeric fields, plus category frequency plots."""
    charts = {"numeric": {}, "categorical": {}}
    numeric_cols = [c for c in df.select_dtypes(include="number").columns if "id" not in c.lower()]
    for col in numeric_cols:
        values = df[col].dropna()
        if values.empty:
            continue
        hist = px.histogram(df, x=col, nbins=25, color_discrete_sequence=[NEON[0]])
        charts["numeric"][f"{col} — distribution"] = _theme(hist)
        box = px.box(df, y=col, points="outliers", color_discrete_sequence=[NEON[1]])
        charts["numeric"][f"{col} — boxplot"] = _theme(box)

    # Include parsed symptom duration as a numeric EDA variable.
    if "symptom_duration_days" in df:
        values = df["symptom_duration_days"].dropna()
        if not values.empty:
            hist = px.histogram(df, x="symptom_duration_days", nbins=20, color_discrete_sequence=[NEON[2]])
            charts["numeric"]["symptom duration — distribution"] = _theme(hist)
            box = px.box(df, y="symptom_duration_days", points="outliers", color_discrete_sequence=[NEON[3]])
            charts["numeric"]["symptom duration — boxplot"] = _theme(box)

    cat_cols = [c for c in df.select_dtypes(include=["object", "string"]).columns
                if c not in {"patient_id", "fullname", "mobile", "email", "aadhaar", "address",
                             "emergency_name", "emergency_number", "policy_number"}]
    for col in cat_cols:
        fig = _count_chart(df, col, title=f"Distribution: {col.replace('_',' ').title()}", limit=15)
        if fig is not None:
            charts["categorical"][col] = fig

    outlier_rows = []
    for col in numeric_cols + (["symptom_duration_days"] if "symptom_duration_days" in df else []):
        s = pd.to_numeric(df[col], errors="coerce").dropna()
        if len(s) < 4:
            continue
        q1, q3 = s.quantile([.25, .75])
        iqr = q3 - q1
        low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        mask = pd.to_numeric(df[col], errors="coerce").lt(low) | pd.to_numeric(df[col], errors="coerce").gt(high)
        outlier_rows.append({
            "column": col, "Q1": round(q1, 2), "Q3": round(q3, 2),
            "IQR": round(iqr, 2), "lower_bound": round(low, 2),
            "upper_bound": round(high, 2), "outlier_count": int(mask.sum())
        })
    outliers = pd.DataFrame(outlier_rows)
    return charts, outliers
