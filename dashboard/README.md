# HDFC Bank Credit Risk Dashboard

Interactive Streamlit dashboard built for the synthetic HDFC Retail Banking Analytics classroom dataset.

## Data Sources
- **Local:** reads `data/raw/hdfc.db` in read-only mode (including exact defaulted principal exposure).
- **Streamlit Community Cloud:** falls back to `dashboard/data/credit_risk_facts.csv`, an identifier-free grouped summary built by `scripts/build_dashboard_facts.py` (no customer IDs or loan IDs).

## Dashboard Views (2 Tabs)
1. **Overview:** KPI cards with quarterly sparklines, animated **Capital & exposure flow** strip, default rates by loan type, income band, delinquency count, and customer segment (with portfolio-average reference lines), plus an interactive quarterly portfolio trend.
2. **Risk analysis:** interactive 2D risk concentration heatmap, exposure vs. default rate bubble chart, delinquency bucket breakdown, interactive segment summary table with CSV download, and an expandable **Post-churn disbursal audit** (`sql/03_loans_after_churn.sql`).

## Sidebar Filters
- Disbursal date range
- Loan type, income band, and customer segment
- Prior delinquency count slider (`0–6`)
- **Exclude post-churn loans** toggle (enabled by default)
- **Reset all filters** button

## Run Locally
From the repository root:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

## Deploy to Streamlit Community Cloud
Push this repository to GitHub, connect it on [share.streamlit.io](https://share.streamlit.io), and set **Main file path** to `streamlit_app.py`.

> Note: This is a classroom project using synthetic training data. It is not real HDFC Bank data and should not be used for real banking decisions.
