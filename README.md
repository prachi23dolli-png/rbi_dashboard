# 📡 India Macro Pulse Dashboard

**Institutional Liquidity & INR Monitoring Engine**

A Bloomberg-lite Indian macro terminal MVP built with Python and Streamlit.
Models the full transmission chain: **RBI Action → Liquidity → INR → Bonds → Equities → Retail Impact**

---

## Overview

This dashboard provides a single-pane institutional-style view of Indian macro conditions, covering:

- **RBI Liquidity Operations** — Repo, Reverse Repo, OMO, FX Swaps, VRR
- **Net System Liquidity** — Calculation, regime classification, trend
- **INR Stress Engine** — Composite score from DXY, Brent, USD/INR, yield
- **Liquidity Regime Classifier** — Severe Deficit → Excess Liquidity scale
- **Retail Impact Simulator** — EMI, inflation, purchasing power, SIP outlook
- **Macro Signal Generator** — Equity, INR, Bond outlooks + action catalysts
- **Sector Macro Sensitivity** — Heatmap + rotation signals
- **30-Day Forecast** — Probability-based macro regime prediction

---

## Architecture

```
rbi_macro_dashboard/
│
├── app.py                    ← Original Streamlit entry point
├── app_v2.py                 ← Reorganized dashboard (recommended)
├── requirements.txt
├── README.md
├── .streamlit/
│   └── config.toml           ← Theme & server config
│
├── data/
│   └── rbi_liquidity.xlsx    ← RBI operations data
│
├── modules/
│   ├── __init__.py
│   ├── market_data.py        ← yfinance live data + fallbacks
│   ├── rbi_data.py           ← RBI liquidity data loader
│   ├── liquidity_engine.py   ← Net liquidity + regime classifier
│   ├── inr_stress.py         ← INR composite stress model
│   ├── retail_impact.py      ← EMI / inflation / purchasing power
│   ├── signals.py            ← Macro signal generator
│   ├── charts.py             ← Plotly chart factory
│   ├── heatmaps.py           ← Sector & macro heatmaps
│   ├── fii_dii.py            ← Institutional flow tracker
│   ├── forex_reserves.py     ← FX reserve monitor
│   ├── gsec_engine.py        ← G-Sec spread engine
│   ├── sector_model.py       ← Sector sensitivity model
│   ├── prediction_engine.py  ← 30-day macro forecast
│   ├── liquidity_squeeze.py  ← Squeeze detection
└── model V2/                 ← Legacy model backups
```

---

## Quick Start

### Prerequisites
- Python 3.11+

### Install

```bash
cd rbi_macro_dashboard
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### Run

```bash
# Original layout
streamlit run app.py

# Reorganized, cleaner layout (recommended)
streamlit run app_v2.py
```

---

## Deployment on Streamlit Community Cloud

This dashboard is ready to deploy. Follow these steps:

### Step 1: Push to GitHub

```bash
# Create a new repo on GitHub, then:
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/YOUR_USERNAME/rbi-macro-dashboard.git
git push -u origin main
```

### Step 2: Deploy on Streamlit Cloud

1. Go to **[share.streamlit.io](https://share.streamlit.io)** and sign in with GitHub
2. Click **"New app"** → select your repo `YOUR_USERNAME/rbi-macro-dashboard`
3. Set:
   - **Branch:** `main`
   - **Main file:** `app_v2.py`
4. Click **"Deploy"**
5. Your dashboard will be live at: `https://YOUR_APP_NAME.streamlit.app`

### Configuration files included

| File | Purpose |
|---|---|
| `.streamlit/config.toml` | Dark theme matching dashboard CSS |
| `requirements.txt` | Minimal, fast-installing dependencies |
| `data/rbi_liquidity.xlsx` | Real RBI operations data |

### Live data note

The dashboard uses **yfinance** for live market data (USD/INR, DXY, Brent, Nifty).
On Streamlit Cloud, these API calls work seamlessly.
The RBI Excel data file is deployed alongside the app.

---

## Data Sources

| Data | Source | Fallback |
|---|---|---|
| USD/INR, DXY, Brent, Nifty, BankNifty | yfinance (live) | Synthetic series |
| India 10Y Yield | Synthetic model | Seeded simulation |
| RBI Liquidity Operations | `rbi_liquidity.xlsx` | N/A |

---

## Configuration

Key parameters are tunable without touching app logic:

- **`modules/inr_stress.py`** → `ANCHORS` dict: adjust anchor ranges
- **`modules/liquidity_engine.py`** → `THRESHOLDS` dict: adjust regime cutoffs (₹ Crore)
- **`modules/retail_impact.py`** → Base lending rate (default 9.5%), loan tenure

---

## Disclaimer

> This dashboard is a **research prototype** for educational and analytical purposes.
> It does not constitute investment advice. RBI operational data is simulated.
> Market data via yfinance is subject to their terms of service.

---

*Built with Python · Streamlit · Plotly · yfinance*
