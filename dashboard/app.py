from __future__ import annotations

import html
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import streamlit as st


st.set_page_config(
    page_title="HDFC Bank | Credit Risk Dashboard",
    page_icon=":material/credit_score:",
    layout="wide",
    initial_sidebar_state="expanded",
)

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "raw" / "hdfc.db"
PUBLIC_FACTS_PATH = ROOT / "dashboard" / "data" / "credit_risk_facts.csv"
HEADER_LOGO_PATH = ROOT / "dashboard" / "assets" / "hdfc_symbol_header.png"
SIDEBAR_LOGO_PATH = ROOT / "dashboard" / "assets" / "hdfc_wordmark_sidebar.png"
ALL = "All"
USE_SIDEBAR = "Use sidebar"
INCOME_ORDER = ["<3L", "3-6L", "6-10L", "10-20L", "20L+"]


def open_database(path: str) -> sqlite3.Connection:
    uri_path = quote(Path(path).resolve().as_posix(), safe="/:")
    return sqlite3.connect(f"file:{uri_path}?mode=ro", uri=True)


@st.cache_data(ttl=600, max_entries=4, show_spinner="Loading credit portfolio…")
def load_portfolio(path: str, modified_ns: int) -> pd.DataFrame:
    del modified_ns  # Database modification time is part of the cache key.
    query = """
        SELECT l.loan_type, l.principal_inr, l.interest_rate,
               l.disbursal_date, l.delinquency_count, l.default_flag,
               c.income_band, c.segment, c.churn_date
        FROM loans AS l
        JOIN customers AS c ON c.customer_id = l.customer_id
    """
    with closing(open_database(path)) as connection:
        data = pd.read_sql_query(query, connection)
    data["disbursal_date"] = pd.to_datetime(data["disbursal_date"], errors="coerce")
    data["churn_date"] = pd.to_datetime(data["churn_date"], errors="coerce")
    data["delinquency_count"] = data["delinquency_count"].fillna(0).astype(int)
    data["default_flag"] = data["default_flag"].fillna(0).astype(int)
    data["after_churn"] = (
        data["churn_date"].notna()
        & data["disbursal_date"].notna()
        & (data["disbursal_date"] > data["churn_date"])
    )
    data["loan_count"] = 1
    data["default_count"] = data["default_flag"]
    data["principal_sum"] = data["principal_inr"]
    data["interest_sum"] = data["interest_rate"]
    return data[[
        "loan_type", "income_band", "segment", "disbursal_date",
        "delinquency_count", "after_churn", "loan_count", "default_count",
        "principal_sum", "interest_sum",
    ]]


@st.cache_data(ttl=600, max_entries=2, show_spinner="Loading the published portfolio…")
def load_published_facts(path: str, modified_ns: int) -> pd.DataFrame:
    del modified_ns
    data = pd.read_csv(path, parse_dates=["disbursal_date"])
    data["delinquency_count"] = data["delinquency_count"].fillna(0).astype(int)
    data["after_churn"] = data["after_churn"].astype(bool)
    return data


def summarize(data: pd.DataFrame, group_by: str) -> pd.DataFrame:
    result = data.groupby(group_by, as_index=False, observed=True).agg(
        loans=("loan_count", "sum"),
        defaults=("default_count", "sum"),
    )
    result["default_rate"] = result["defaults"] / result["loans"]
    return result


def loan_total(data: pd.DataFrame) -> int:
    return int(data["loan_count"].sum())


def default_total(data: pd.DataFrame) -> int:
    return int(data["default_count"].sum())


def filter_frame(data: pd.DataFrame, income=ALL, segment=ALL, loan_type=ALL) -> pd.DataFrame:
    result = data
    if income != ALL:
        result = result[result["income_band"] == income]
    if segment != ALL:
        result = result[result["segment"] == segment]
    if loan_type != ALL:
        result = result[result["loan_type"] == loan_type]
    return result


def resolve_chart_filter(choice: str, sidebar_choice: str) -> str:
    return sidebar_choice if choice == USE_SIDEBAR else choice


def panel_heading(title: str, subtitle: str) -> None:
    st.html(
        f'<div class="panel-heading"><div class="panel-title">{html.escape(title)}</div>'
        f'<div class="panel-subtitle">{html.escape(subtitle)}</div></div>'
    )


def render_header(as_of: str) -> None:
    with st.container(border=False, key="dashboard-title-banner"):
        logo_col, title_col, date_col = st.columns([0.07, 0.70, 0.23], vertical_alignment="center", gap="small")
        with logo_col:
            if HEADER_LOGO_PATH.is_file():
                st.image(str(HEADER_LOGO_PATH), width=42)
            else:
                st.markdown("**HDFC**")
        with title_col:
            st.markdown("### HDFC Retail Banking Analytics — Credit Risk Dashboard")
            st.caption("Portfolio & Default Analysis")
        with date_col:
            with st.container(horizontal_alignment="right", gap=None):
                st.caption("PORTFOLIO SNAPSHOT")
                st.markdown(f"**Through {as_of}**")


def reset_filters(default_values: dict) -> None:
    for key, value in default_values.items():
        st.session_state[key] = value


st.html(
    """
    <style>
    @keyframes hdfcFadeIn {
      from { opacity:.72; }
      to { opacity:1; }
    }
    .block-container { padding-top:.4rem; padding-bottom:.45rem; max-width:100%; }
    [data-testid="stVerticalBlock"] { gap:.42rem; }
    h1 { color:#172B4D; font-size:1.65rem !important; line-height:1.2; margin:.05rem 0; animation:hdfcFadeIn .45s ease-out; }
    .panel-heading { color:#fff; background:linear-gradient(100deg,#1E497E 0%,#315E91 62%,#C41230 100%);
      border-radius:7px; padding:7px 10px; margin:0 0 8px; min-height:38px; box-sizing:border-box; }
    .panel-title { font-size:13px; line-height:1.15; font-weight:700; }
    .panel-subtitle { font-size:9px; opacity:.92; margin-top:2px; }
    .st-key-risk-type-card, .st-key-risk-income-card, .st-key-risk-late-card, .st-key-risk-segment-card,
    .st-key-risk-takeaways { background:#fff; border:1px solid #D7DFE9; border-radius:10px;
      padding:10px 12px; box-shadow:0 2px 8px rgba(20,42,70,.05); }
    .st-key-dashboard-title-banner {
      background:#1C3557; border-top:4px solid #C41230; border-radius:8px;
      padding:.45rem .75rem; min-height:78px; margin-bottom:.45rem; overflow:visible;
      animation:hdfcFadeIn .45s ease-out;
    }
    .st-key-dashboard-title-banner [data-testid="stVerticalBlock"] { gap:0; }
    .st-key-dashboard-title-banner h3,
    .st-key-dashboard-title-banner [data-testid="stMarkdownContainer"] { color:#fff !important; }
    .st-key-dashboard-title-banner h3 { font-size:1rem; line-height:1.2; margin:.05rem 0; }
    .st-key-dashboard-title-banner [data-testid="stCaptionContainer"] { color:#E1E8F2; }
    .st-key-dashboard-title-banner [data-testid="stImage"] img { background:#fff; padding:2px; border-radius:5px; }
    .st-key-portfolio-kpis [data-testid="stMetric"] {
      padding:.35rem .5rem; min-height:65px; transition:transform .18s ease, box-shadow .18s ease;
    }
    .st-key-portfolio-kpis [data-testid="stMetric"]:hover {
      transform:translateY(-2px); box-shadow:0 5px 14px rgba(24,35,52,.10);
    }
    [data-testid="stMetricLabel"] { font-size:.76rem; }
    [data-testid="stMetricValue"] { font-size:1.38rem; }
    div[data-testid="stTabs"] button[aria-selected="true"] { border-bottom-color:#C9001B; color:#B00018; }
    div[data-testid="stTabs"] button { font-size:.88rem; padding:.4rem .7rem; }
    [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2 { font-size:1.05rem; }
    [data-testid="stSidebar"] [data-testid="stCaptionContainer"] { color:#C2C4CB; }
    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after { animation-duration:.01ms !important; transition-duration:.01ms !important; }
    }
    </style>
    """
)

try:
    if DB_PATH.is_file():
        portfolio = load_portfolio(str(DB_PATH), DB_PATH.stat().st_mtime_ns)
        data_source = "local SQLite database"
    elif PUBLIC_FACTS_PATH.is_file():
        portfolio = load_published_facts(str(PUBLIC_FACTS_PATH), PUBLIC_FACTS_PATH.stat().st_mtime_ns)
        data_source = "published anonymized summary data"
    else:
        st.error("Dashboard data is missing. Add the database locally or restore the published summary file.")
        st.stop()
except (sqlite3.Error, OSError, pd.errors.DatabaseError, ValueError) as error:
    st.error(f"Could not load the credit-risk data: {error}")
    st.stop()
if portfolio.empty:
    st.error("The loans table is empty.")
    st.stop()

income_options = [value for value in INCOME_ORDER if value in portfolio["income_band"].dropna().unique()]
income_options += sorted(set(portfolio["income_band"].dropna()) - set(income_options))
segment_options = sorted(portfolio["segment"].dropna().unique().tolist())
loan_type_options = sorted(portfolio["loan_type"].dropna().unique().tolist())
min_late = int(portfolio["delinquency_count"].min())
max_late = int(portfolio["delinquency_count"].max())
min_date = portfolio["disbursal_date"].min().date()
max_date = portfolio["disbursal_date"].max().date()
as_of = max_date.strftime("%d %b %Y")
flagged_all = portfolio[portfolio["after_churn"]]
flagged_loan_total = loan_total(flagged_all)

DEFAULT_FILTERS = {
    "global_date_range": (min_date, max_date),
    "global_loan_type": ALL,
    "global_income_band": ALL,
    "global_segment": ALL,
    "global_exclude_after_churn": False,
    "type_income_filter": USE_SIDEBAR,
    "type_segment_filter": USE_SIDEBAR,
    "income_type_filter": USE_SIDEBAR,
    "income_segment_filter": USE_SIDEBAR,
    "late_type_filter": USE_SIDEBAR,
    "late_income_filter": USE_SIDEBAR,
    "late_count_filter": (min_late, max_late),
    "segment_type_filter": USE_SIDEBAR,
    "segment_income_filter": USE_SIDEBAR,
}
for key, value in DEFAULT_FILTERS.items():
    st.session_state.setdefault(key, value)

render_header(as_of)
st.caption(
    "Credit Risk Head · Decision: which loans need tighter checks?  |  "
    "Historical classroom portfolio rates; not individual predictions or causal findings."
)

# Portfolio-wide filters stay in the sidebar. Each chart has an independent
# filter row above it, with a "Use sidebar" option for the global selection.
with st.sidebar:
    if SIDEBAR_LOGO_PATH.is_file():
        st.image(str(SIDEBAR_LOGO_PATH), width=150)
    st.markdown("## Main filters")
    st.date_input(
        "Disbursal date range", min_value=min_date, max_value=max_date,
        format="YYYY-MM-DD", key="global_date_range",
    )
    st.selectbox("Loan type", [ALL, *loan_type_options], key="global_loan_type")
    st.selectbox("Income band", [ALL, *income_options], key="global_income_band")
    st.selectbox("Customer segment", [ALL, *segment_options], key="global_segment")
    st.checkbox("Exclude loans dated after churn", key="global_exclude_after_churn")
    st.button(
        "Reset all filters", icon=":material/refresh:", type="secondary", width="stretch",
        on_click=reset_filters, args=(DEFAULT_FILTERS,),
    )
    st.caption(f"Data quality: {flagged_loan_total:,} loans fall after the linked customer’s churn date.")

date_value = st.session_state["global_date_range"]
if isinstance(date_value, (tuple, list)):
    start_date = date_value[0] or min_date
    end_date = (date_value[1] if len(date_value) > 1 else None) or max_date
else:
    start_date = end_date = date_value
if start_date > end_date:
    start_date, end_date = end_date, start_date

portfolio_view = portfolio[portfolio["disbursal_date"].dt.date.between(start_date, end_date)]
portfolio_view = filter_frame(
    portfolio_view,
    income=st.session_state["global_income_band"],
    segment=st.session_state["global_segment"],
    loan_type=st.session_state["global_loan_type"],
)
if st.session_state["global_exclude_after_churn"]:
    portfolio_view = portfolio_view[~portfolio_view["after_churn"]]
if portfolio_view.empty:
    st.warning("No loans match the portfolio filters.")
    st.stop()

loan_count = loan_total(portfolio_view)
default_count = default_total(portfolio_view)
default_rate = default_count / loan_count
principal = float(portfolio_view["principal_sum"].sum())
avg_interest = float(portfolio_view["interest_sum"].sum() / loan_count)

with st.sidebar:
    with st.container(border=True):
        st.markdown("**Current selection**")
        st.caption(
            f"{st.session_state['global_loan_type']}  ·  "
            f"{st.session_state['global_income_band']}  ·  "
            f"{st.session_state['global_segment']}"
        )
        st.markdown(f"**{loan_count:,} loans**  ·  {default_count:,} defaults")
        st.caption(f"Source: {data_source}")

with st.container(key="portfolio-kpis"):
    kpi_a, kpi_b, kpi_c = st.columns(3, gap="small")
    with kpi_a:
        st.metric("Loans in scope", f"{loan_count:,}", border=True)
    with kpi_b:
        st.metric("Loans in default", f"{default_count:,}", border=True)
    with kpi_c:
        st.metric("Observed default rate", f"{default_rate:.2%}", border=True)
st.caption(f"Principal in scope ₹{principal:,.0f}  ·  Average interest rate {avg_interest:.2f}%  ·  Metrics follow the sidebar filters")

overview_tab, risk_tab = st.tabs(["Portfolio overview", "Risk analysis"])
chart_income_options = [USE_SIDEBAR, ALL, *income_options]
chart_segment_options = [USE_SIDEBAR, ALL, *segment_options]
chart_loan_options = [USE_SIDEBAR, ALL, *loan_type_options]

with overview_tab:
    left, right = st.columns(2, gap="medium", vertical_alignment="top")
    with left:
        with st.container(border=True, key="risk-type-card"):
            panel_heading("1. Default rate by loan type", "Loan mix and observed default rate")
            f_income, f_segment = st.columns(2, gap="small")
            with f_income:
                type_income_choice = st.selectbox("Income band", chart_income_options, key="type_income_filter")
            with f_segment:
                type_segment_choice = st.selectbox("Customer segment", chart_segment_options, key="type_segment_filter")
            type_income = resolve_chart_filter(type_income_choice, st.session_state["global_income_band"])
            type_segment = resolve_chart_filter(type_segment_choice, st.session_state["global_segment"])
            type_data = filter_frame(portfolio_view, income=type_income, segment=type_segment)
            type_summary = summarize(type_data, "loan_type").sort_values("default_rate", ascending=False)
            if type_summary.empty:
                st.info("No loan records match these chart filters.")
            else:
                type_chart = type_summary.assign(default_rate_pct=type_summary["default_rate"] * 100)
                st.bar_chart(type_chart, x="loan_type", y="default_rate_pct", y_label="Default rate (%)", height=230)
                st.caption(f"{loan_total(type_data):,} loans  ·  {default_total(type_data):,} defaults  ·  Income {type_income}  ·  Segment {type_segment}")

    with right:
        with st.container(border=True, key="risk-income-card"):
            panel_heading("2. Default rate by income band", "Compare observed portfolio rates across income groups")
            f_type, f_segment = st.columns(2, gap="small")
            with f_type:
                income_type_choice = st.selectbox("Loan type", chart_loan_options, key="income_type_filter")
            with f_segment:
                income_segment_choice = st.selectbox("Customer segment", chart_segment_options, key="income_segment_filter")
            income_type = resolve_chart_filter(income_type_choice, st.session_state["global_loan_type"])
            income_segment = resolve_chart_filter(income_segment_choice, st.session_state["global_segment"])
            income_data = filter_frame(portfolio_view, loan_type=income_type, segment=income_segment)
            income_summary = summarize(income_data, "income_band")
            income_summary["income_band"] = pd.Categorical(income_summary["income_band"], categories=income_options, ordered=True)
            income_summary = income_summary.sort_values("income_band")
            if income_summary.empty:
                st.info("No loan records match these chart filters.")
            else:
                income_chart = income_summary.assign(default_rate_pct=income_summary["default_rate"] * 100)
                st.bar_chart(income_chart, x="income_band", y="default_rate_pct", y_label="Default rate (%)", height=230)
                st.caption(f"{loan_total(income_data):,} loans  ·  {default_total(income_data):,} defaults  ·  Loan type {income_type}  ·  Segment {income_segment}")

    with st.container(border=True, key="risk-takeaways"):
        panel_heading("Key takeaways", "Highest observed rates in the current sidebar selection")
        take_a, take_b, take_c = st.columns(3, gap="small")
        with take_a:
            top_type = summarize(portfolio_view, "loan_type").sort_values("default_rate", ascending=False).head(1)
            if not top_type.empty:
                row = top_type.iloc[0]
                st.markdown(f"**Loan type  ·  {row['loan_type']}**")
                st.write(f"{row['default_rate']:.2%}  |  {int(row['defaults']):,} defaults from {int(row['loans']):,} loans")
        with take_b:
            top_income = summarize(portfolio_view, "income_band").sort_values("default_rate", ascending=False).head(1)
            if not top_income.empty:
                row = top_income.iloc[0]
                st.markdown(f"**Income band  ·  {row['income_band']}**")
                st.write(f"{row['default_rate']:.2%}  |  {int(row['defaults']):,} defaults from {int(row['loans']):,} loans")
        with take_c:
            top_segment = summarize(portfolio_view, "segment").sort_values("default_rate", ascending=False).head(1)
            if not top_segment.empty:
                row = top_segment.iloc[0]
                st.markdown(f"**Customer segment  ·  {row['segment']}**")
                st.write(f"{row['default_rate']:.2%}  |  {int(row['defaults']):,} defaults from {int(row['loans']):,} loans")

with risk_tab:
    left, right = st.columns(2, gap="medium", vertical_alignment="top")
    with left:
        with st.container(border=True, key="risk-late-card"):
            panel_heading("3. Default rate by late payments", "Observed rate by delinquency count")
            f_type, f_income, f_range = st.columns([1, 1, 1.1], gap="small")
            with f_type:
                late_type_choice = st.selectbox("Loan type", chart_loan_options, key="late_type_filter")
            with f_income:
                late_income_choice = st.selectbox("Income band", chart_income_options, key="late_income_filter")
            with f_range:
                low_late, high_late = st.slider("Late payment range", min_value=min_late, max_value=max_late, key="late_count_filter")
            late_type = resolve_chart_filter(late_type_choice, st.session_state["global_loan_type"])
            late_income = resolve_chart_filter(late_income_choice, st.session_state["global_income_band"])
            late_data = filter_frame(portfolio_view, loan_type=late_type, income=late_income)
            late_data = late_data[late_data["delinquency_count"].between(low_late, high_late)]
            late_summary = summarize(late_data, "delinquency_count").sort_values("delinquency_count")
            if late_summary.empty:
                st.info("No loan records match these chart filters.")
            else:
                late_chart = late_summary.assign(default_rate_pct=late_summary["default_rate"] * 100)
                st.line_chart(late_chart, x="delinquency_count", y="default_rate_pct", y_label="Default rate (%)", height=245)
                st.caption(f"{loan_total(late_data):,} loans  ·  {default_total(late_data):,} defaults  ·  Loan type {late_type}  ·  Income {late_income}")

    with right:
        with st.container(border=True, key="risk-segment-card"):
            panel_heading("4. Default rate by customer segment", "Compare observed portfolio rates by segment")
            f_type, f_income = st.columns(2, gap="small")
            with f_type:
                segment_type_choice = st.selectbox("Loan type", chart_loan_options, key="segment_type_filter")
            with f_income:
                segment_income_choice = st.selectbox("Income band", chart_income_options, key="segment_income_filter")
            segment_type = resolve_chart_filter(segment_type_choice, st.session_state["global_loan_type"])
            segment_income = resolve_chart_filter(segment_income_choice, st.session_state["global_income_band"])
            segment_data = filter_frame(portfolio_view, loan_type=segment_type, income=segment_income)
            segment_summary = summarize(segment_data, "segment").sort_values("default_rate", ascending=False)
            if segment_summary.empty:
                st.info("No loan records match these chart filters.")
            else:
                segment_chart = segment_summary.assign(default_rate_pct=segment_summary["default_rate"] * 100)
                st.bar_chart(segment_chart, x="segment", y="default_rate_pct", y_label="Default rate (%)", height=245)
                st.caption(f"{loan_total(segment_data):,} loans  ·  {default_total(segment_data):,} defaults  ·  Loan type {segment_type}  ·  Income {segment_income}")

    flagged_view = portfolio_view[portfolio_view["after_churn"]]
    with st.expander("Data quality: loans dated after customer churn", icon=":material/warning:"):
        st.caption(
            f"{loan_total(flagged_view):,} loans in the current selection, including "
            f"{default_total(flagged_view):,} defaults, have a disbursal date after the linked customer’s churn date. "
            "They remain included unless excluded using the global sidebar filter."
        )
        st.dataframe(
            flagged_view[["disbursal_date", "loan_type", "income_band", "segment", "delinquency_count", "loan_count", "default_count"]].rename(columns={
                "disbursal_date": "Disbursal date",
                "loan_type": "Loan type",
                "income_band": "Income band",
                "segment": "Customer segment",
                "delinquency_count": "Late-payment count",
                "loan_count": "Loans",
                "default_count": "Defaults",
            }),
            column_config={
                "Disbursal date": st.column_config.DateColumn("Disbursal date"),
            },
            hide_index=True,
        )

st.caption("Rates describe the supplied classroom dataset. They are not causal findings, credit scores, or individual lending decisions.")
