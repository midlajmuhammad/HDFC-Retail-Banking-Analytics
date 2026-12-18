# HDFC Bank Credit Risk Dashboard

The Streamlit dashboard reads `data/raw/hdfc.db` in read-only mode when it is
available. Streamlit Community Cloud uses `dashboard/data/credit_risk_facts.csv`,
an identifier-free grouped summary built by `scripts/build_dashboard_facts.py`.
It has two
tabs: **Overview** and **Risk analysis**. Four charts compare observed loan
default rates by loan type, income band, delinquency count, and customer segment.

The sidebar holds portfolio-wide filters for date, loan type, income band,
customer segment, and post-churn exclusion. Each chart has its own filter row
above the chart; selecting **Use sidebar** follows the global selection, while
changing a chart filter leaves the other charts unchanged. Use **Reset all
filters** to restore the original view.

From the project root, run:

```powershell
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

In Streamlit Community Cloud, set the main file path to `streamlit_app.py`.

The dashboard uses the supplied HDFC Bank logo, a light main canvas, and a
black filter sidebar. Its compact navy header, three KPI cards, chart panels,
and takeaway strip follow the supplied reference layout. The header fades in
and KPI cards lift slightly on hover, with reduced-motion support. The rates
are descriptive classroom results, not individual predictions or causal
findings.
