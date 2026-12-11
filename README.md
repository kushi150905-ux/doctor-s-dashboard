# PULSE — Doctor Analytics Dashboard

A Streamlit dashboard based on the charts and EDA workflow in **Doctor's dashboard EDA.ipynb**, using the supplied `hims.db`.

## Project structure

- `app.py` — Streamlit frontend, black/neon interface, navigation, filters and visual layout.
- `backend.py` — SQLite loading, data preparation, KPI calculations, dashboard charts, distribution plots and IQR outlier detection.
- `hims.db` — supplied SQLite database (patients and doctors tables).
- `requirements.txt` — Python dependencies.

## Run locally

Use Python 3.10+.

```bash
# 1. Open a terminal in this folder
python -m venv .venv

# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
# .venv\Scripts\Activate.ps1

# 2. Install packages
python -m pip install -r requirements.txt

# 3. Start the dashboard
python -m streamlit run app.py
```

Streamlit will print a local URL, usually `http://localhost:8501`.

## Included visuals

The Overview page includes the notebook's category charts (gender, marital status, area, city, state, blood group, symptoms, current condition, allergies, previous surgery and department), KPI cards, department/allergy sunburst, monthly and day-of-month registration trends, state distribution (choropleth when the GeoJSON source is reachable, otherwise a state bar chart), and doctor counts by department.

The EDA pages separate numeric distributions/histograms, boxplots and categorical frequency charts from the IQR outlier summary.

## Data safety

This dashboard deliberately does **not** display patient names, phone numbers, email addresses, Aadhaar numbers, addresses, emergency contacts, policy numbers, or doctor passwords. Use a properly access-controlled, de-identified dataset before deploying or sharing this dashboard. The demo app has no login/authentication layer; do not expose it publicly with real patient data.

## Notes

- Keep `hims.db` in the same folder as `app.py` and `backend.py`.
- The state choropleth attempts to retrieve the GeoJSON used in the notebook. If offline or blocked, the dashboard automatically falls back to a state-wise bar chart.
- Filters apply to patient-based KPIs and charts. The doctor directory is the non-sensitive roster from the `doctors` table.
# doctor-s-dashboard
# doctor-s-dashboard
# doctor-s-dashboard
# doctor-s-dashboard
