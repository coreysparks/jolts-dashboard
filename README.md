# JOLTS State Explorer

An interactive dashboard for exploring the Bureau of Labor Statistics (BLS) [Job Openings and Labor Turnover Survey (JOLTS)](https://www.bls.gov/jlt/) data at the state level.

Built with [Shiny for Python](https://shiny.posit.co/py/) and [Plotly](https://plotly.com/python/).

---

## Features

- **Single State view** — interactive time-series chart and data table for any U.S. state
- **Compare States view** — overlay two states on the same chart to compare trends side-by-side
- Filter by **metric** (job openings, hires, separations, quits, layoffs, and more) and toggle **seasonal adjustment**
- Hover over any point in the chart to see exact values and dates

---

## Project structure

```
jolts-dashboard/
├── app.py                          # Shiny app
├── prep_jolts.py                   # One-time data download and processing script
├── data/
│   ├── raw/                        # Raw BLS JOLTS files (downloaded by prep_jolts.py)
│   └── processed/
│       └── jolts_state_monthly.parquet   # Processed dataset read by the app
├── requirements.txt
└── pyproject.toml
```

---

## Getting started

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Build the dataset

Downloads raw JOLTS files from BLS and writes the processed parquet. Only needs to be run once (or whenever you want fresh data).

```bash
python prep_jolts.py
```

### 3. Run the app

```bash
shiny run app.py --reload
```

Then open [http://127.0.0.1:8000](http://127.0.0.1:8000) in your browser.

---

## Data

Source: [U.S. Bureau of Labor Statistics — Job Openings and Labor Turnover Survey (JOLTS)](https://www.bls.gov/jlt/)

Raw files are downloaded from the [BLS public time series directory](https://download.bls.gov/pub/time.series/jt/). The following files are used:

| File | Contents |
|---|---|
| `jt.data.1.AllItems` | Monthly observations for all series |
| `jt.series` | Series metadata (state, element, rate/level codes) |
| `jt.state` | State code → name mapping |
| `jt.dataelement` | Data element code → label mapping |
| `jt.ratelevel` | Rate/level code → label mapping |
| `jt.period` | Period code → label mapping |
| `jt.seasonal` | Seasonal adjustment code → label mapping |

---

## Deployment

The app is deployed on [shinyapps.io](https://www.shinyapps.io). To redeploy after updates:

```powershell
.\.conda\Scripts\rsconnect.exe deploy shiny . `
  --account corey-sparks `
  --title "JOLTS State Explorer"
```

---

## Author

**Corey Sparks, Ph.D.**
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-blue?logo=linkedin)](https://www.linkedin.com/in/corey-sparks-ph-d/)
