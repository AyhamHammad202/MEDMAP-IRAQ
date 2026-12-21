# MEDMAP IRAQ

Streamlit dashboard for Baghdad clinic locations, healthcare accessibility, simulated patient flow, and environmental observations. Academic project by Ayham, Aya, Yaqeen and Nahida. Simulation results are estimates.

## Run locally

Use Python 3.12 from the repository root.

```sh
python -m pip install -r requirements.txt
python -m streamlit run Scripts/app.py
```

## Streamlit Community Cloud

Select the main branch, set the entry point to Scripts/app.py and choose Python 3.12. Dependencies are pinned in requirements.txt.

This repository contains the runtime data. The SQLite file includes only the center identifiers and road distances queried by the app. The original GIS processing archive is separate.
