# N100 Financial Intelligence Platform

## Overview
A comprehensive financial analytics platform for all 92 Nifty 100 companies, covering:
- **ETL Pipeline**: 12 Excel source files loaded into a validated SQLite database (`db/nifty100.db`)
- **Financial Ratio Engine**: 50+ KPIs computed across all companies and years
- **Screener Engine**: 6 preset filters + custom threshold filtering with composite quality scoring
- **Peer Comparison**: Percentile rankings across 11 peer groups + radar chart visualizations
- **Streamlit Dashboard**: 8-screen interactive analytics platform

---

## Project Structure
```
N100 FINANCIAL INTELLIGENCE PLATFORM/
├── db/
│   ├── nifty100.db           # Main SQLite database (10 tables)
│   └── schema.sql            # Table definitions
├── src/
│   ├── etl/                  # Sprint 1 — Data Ingestion & ETL
│   │   ├── loader.py
│   │   └── validator.py
│   ├── analytics/            # Sprint 2 & 3 — Ratio Engine, CAGR, Cash Flow
│   │   ├── ratios.py
│   │   ├── cagr.py
│   │   ├── cashflow_kpis.py
│   │   ├── engine.py
│   │   ├── peer.py
│   │   └── valuation.py
│   ├── screener/             # Sprint 3 — Screener Engine
│   │   └── engine.py
│   └── dashboard/            # Sprint 4 — Streamlit Dashboard
│       ├── app.py            # Main entry point
│       ├── pages/
│       │   ├── 01_home.py
│       │   ├── 02_profile.py
│       │   ├── 03_screener.py
│       │   ├── 04_peers.py
│       │   ├── 05_trends.py
│       │   ├── 06_sectors.py
│       │   ├── 07_capital.py
│       │   └── 08_reports.py
│       └── utils/
│           └── db.py         # Cached database query functions
├── config/
│   └── screener_config.yaml  # Analyst-editable screener presets
├── output/
│   ├── screener_output.xlsx  # 6-sheet screener results
│   ├── peer_comparison.xlsx  # 11-sheet peer group analysis
│   ├── valuation_summary.xlsx# Valuation flags for all companies
│   ├── valuation_flags.csv   # Caution/Discount flagged companies
│   ├── ratio_edge_cases.log  # Anomaly log from ratio engine
│   └── capital_allocation.csv# Capital allocation patterns
├── reports/
│   └── radar_charts/         # PNG radar charts per company
├── tests/
│   ├── etl/                  # Sprint 1 unit tests
│   ├── kpi/                  # Sprint 2 unit tests
│   ├── screener/             # Sprint 3 unit tests
│   └── peer/
├── requirements.txt
├── Makefile
└── README.md
```

---

## Quick Start

### 1. Set Up Environment
```bash
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
```

### 2. Load & Validate Data (Sprint 1)
```bash
python src/etl/loader.py
python src/etl/validator.py
```

### 3. Compute Financial Ratios (Sprint 2)
```bash
python src/analytics/engine.py
```

### 4. Run Screener & Peer Engine (Sprint 3)
```bash
python src/screener/engine.py
python src/analytics/peer.py
```

### 5. Run Valuation Module (Sprint 4)
```bash
python src/analytics/valuation.py
```

### 6. Launch the Dashboard 🚀
```bash
streamlit run src/dashboard/app.py
```
Dashboard opens at **http://localhost:8501**

---

## Dashboard Screens

| Screen | File | Description |
|--------|------|-------------|
| 🏠 Home | `01_home.py` | 6 market KPI tiles, sector donut chart, Top-5 companies |
| 🏢 Company Profile | `02_profile.py` | Search any ticker/company, 10-yr charts, pros & cons |
| 🔍 Screener | `03_screener.py` | 10 metric sliders + 6 preset buttons, CSV export |
| 👥 Peer Comparison | `04_peers.py` | Radar chart vs peer avg, colour-coded KPI table |
| 📉 Trend Analysis | `05_trends.py` | Overlay up to 3 metrics over 10 years with YoY % |
| 🏭 Sector Analysis | `06_sectors.py` | Bubble chart (Revenue × ROE × MCap), median bar |
| 💰 Capital Allocation | `07_capital.py` | Treemap of 8 cash flow patterns across 92 companies |
| 📄 Annual Reports | `08_reports.py` | Company report links with 404 detection badges |

---

## Running Tests
```bash
pytest
```
All 73 unit tests covering ETL normalization, KPI formulas, CAGR edge cases, and cash flow logic.
