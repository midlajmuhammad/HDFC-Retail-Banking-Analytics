from __future__ import annotations

import html
import sqlite3
from contextlib import closing
from pathlib import Path
from urllib.parse import quote

import altair as alt
import pandas as pd
import streamlit as st


st.set_page_config(
    page_title="HDFC Bank | Credit Risk Dashboard",
    page_icon=":material/credit_score:",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Paths & constants
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "raw" / "hdfc.db"
FACTS_PATH = ROOT / "dashboard" / "data" / "credit_risk_facts.csv"
HEADER_LOGO_PATH = ROOT / "dashboard" / "assets" / "hdfc_symbol_header.png"

INCOME_ORDER = ["<3L", "3-6L", "6-10L", "10-20L", "20L+"]
DELINQUENCY_BUCKET_ORDER = ["0 (Clean)", "1-2", "3-4", "5-6"]

PRIMARY_RED = "#C9001B"
NAVY = "#1E3A5F"
SLATE_BLUE = "#325D88"
TEAL = "#27936E"
AMBER = "#D18A18"
PURPLE = "#8C5BA8"
MUTED_GRAY = "#6B7280"
GRID_GRAY = "#E5E7EB"


# ---------------------------------------------------------------------------
# Data loading (cached; read-only DB locally, identifier-free CSV on Cloud)
# ---------------------------------------------------------------------------
def _open_sqlite_readonly(path: str) -> sqlite3.Connection:
    uri_path = quote(Path(path).resolve().as_posix(), safe="/:")
    return sqlite3.connect(f"file:{uri_path}?mode=ro", uri=True)


def _prepare_facts(raw: pd.DataFrame) -> pd.DataFrame:
    df = raw.copy()
    df["disbursal_date"] = pd.to_datetime(df["disbursal_date"], errors="coerce")
    df = df.dropna(subset=["disbursal_date"]).copy()
    df["loan_type"] = df["loan_type"].fillna("Unknown").astype(str)
    df["income_band"] = df["income_band"].fillna("Unknown").astype(str)
    df["segment"] = df["segment"].fillna("Unknown").astype(str)
    df["delinquency_count"] = pd.to_numeric(df["delinquency_count"], errors="coerce").fillna(0).astype(int)
    df["after_churn"] = df["after_churn"].fillna(0).astype(int).astype(bool)
    df["loan_count"] = pd.to_numeric(df["loan_count"], errors="coerce").fillna(0).astype(int)
    df["default_count"] = pd.to_numeric(df["default_count"], errors="coerce").fillna(0).astype(int)
    df["principal_sum"] = pd.to_numeric(df["principal_sum"], errors="coerce").fillna(0.0)
    if "default_principal_sum" in df.columns:
        df["default_principal_sum"] = pd.to_numeric(df["default_principal_sum"], errors="coerce").fillna(0.0)
    else:
        df["default_principal_sum"] = 0.0
    df["interest_sum"] = pd.to_numeric(df["interest_sum"], errors="coerce").fillna(0.0)
    df["year"] = df["disbursal_date"].dt.year.astype(int)
    df["quarter"] = df["year"].astype(str) + " Q" + df["disbursal_date"].dt.quarter.astype(str)
    df["delinquency_bucket"] = df["delinquency_count"].apply(
        lambda x: "0 (Clean)" if x <= 0 else ("1-2" if x <= 2 else ("3-4" if x <= 4 else "5-6"))
    )
    return df


@st.cache_data(ttl=600, max_entries=2, show_spinner="Loading credit portfolio from SQLite...")
def load_from_sqlite(path: str, modified_ns: int) -> pd.DataFrame:
    del modified_ns  # File mtime is part of cache invalidation key.
    query = """
        SELECT
            l.disbursal_date,
            l.loan_type,
            c.income_band,
            c.segment,
            COALESCE(l.delinquency_count, 0) AS delinquency_count,
            CASE
                WHEN c.churn_date IS NOT NULL AND l.disbursal_date > c.churn_date
                THEN 1 ELSE 0
            END AS after_churn,
            COUNT(*) AS loan_count,
            SUM(COALESCE(l.default_flag, 0)) AS default_count,
            SUM(COALESCE(l.principal_inr, 0)) AS principal_sum,
            SUM(CASE WHEN COALESCE(l.default_flag, 0) = 1 THEN COALESCE(l.principal_inr, 0) ELSE 0 END)
                AS default_principal_sum,
            SUM(COALESCE(l.interest_rate, 0)) AS interest_sum
        FROM loans AS l
        JOIN customers AS c ON c.customer_id = l.customer_id
        GROUP BY
            l.disbursal_date, l.loan_type, c.income_band, c.segment,
            COALESCE(l.delinquency_count, 0), after_churn
    """
    with closing(_open_sqlite_readonly(path)) as conn:
        raw = pd.read_sql_query(query, conn)
    return _prepare_facts(raw)


@st.cache_data(ttl=600, max_entries=2, show_spinner="Loading published credit risk facts...")
def load_from_facts_csv(path: str, modified_ns: int) -> pd.DataFrame:
    del modified_ns
    raw = pd.read_csv(path)
    df = _prepare_facts(raw)
    # Facts CSV does not store default_principal_sum separately; approximate exposure-at-risk safely as unavailable.
    if "default_principal_sum" not in raw.columns:
        df["has_exact_ead"] = False
    else:
        df["has_exact_ead"] = True
    return df


def load_credit_data() -> tuple[pd.DataFrame, str, bool]:
    """Return (facts_df, source_label, has_exact_default_principal)."""
    if DB_PATH.is_file():
        df = load_from_sqlite(str(DB_PATH), DB_PATH.stat().st_mtime_ns)
        return df, "Local SQLite DB (read-only)", True
    if FACTS_PATH.is_file():
        df = load_from_facts_csv(str(FACTS_PATH), FACTS_PATH.stat().st_mtime_ns)
        has_ead = bool(df["has_exact_ead"].iloc[0]) if not df.empty else False
        return df, "Published summary CSV (anonymized)", has_ead
    st.error(
        "No credit risk dataset found. Place `data/raw/hdfc.db` locally or generate "
        "`dashboard/data/credit_risk_facts.csv` with `python scripts/build_dashboard_facts.py`.",
        icon=":material/error:",
    )
    st.stop()


# ---------------------------------------------------------------------------
# Aggregation & formatting helpers
# ---------------------------------------------------------------------------
def format_inr_crores(value: float) -> str:
    crores = value / 1e7
    if crores >= 100:
        return f"₹{crores:,.1f} Cr"
    if crores >= 1:
        return f"₹{crores:,.2f} Cr"
    lakhs = value / 1e5
    return f"₹{lakhs:,.1f} L"


def format_inr_lakhs(value: float) -> str:
    return f"₹{value / 1e5:,.2f} L"


def compute_portfolio_metrics(df: pd.DataFrame, has_exact_ead: bool) -> dict[str, float]:
    loans = int(df["loan_count"].sum())
    defaults = int(df["default_count"].sum())
    principal = float(df["principal_sum"].sum())
    interest_sum = float(df["interest_sum"].sum())
    default_rate = (defaults / loans) if loans > 0 else 0.0
    avg_ticket = (principal / loans) if loans > 0 else 0.0
    avg_interest = (interest_sum / loans) if loans > 0 else 0.0
    if has_exact_ead:
        default_exposure = float(df["default_principal_sum"].sum())
    else:
        # Proportional estimate when running strictly from pre-aggregated CSV without default_principal_sum.
        default_exposure = principal * default_rate
    return {
        "loans": loans,
        "defaults": defaults,
        "default_rate": default_rate,
        "principal": principal,
        "default_exposure": default_exposure,
        "avg_ticket": avg_ticket,
        "avg_interest": avg_interest,
    }


def aggregate_group(
    df: pd.DataFrame,
    group_cols: list[str],
    has_exact_ead: bool,
) -> pd.DataFrame:
    agg_dict: dict[str, tuple[str, str]] = {
        "loans": ("loan_count", "sum"),
        "defaults": ("default_count", "sum"),
        "principal_inr": ("principal_sum", "sum"),
        "interest_sum": ("interest_sum", "sum"),
    }
    if has_exact_ead:
        agg_dict["default_principal_inr"] = ("default_principal_sum", "sum")
    grouped = df.groupby(group_cols, as_index=False, dropna=False).agg(**agg_dict)
    grouped["default_rate"] = (grouped["defaults"] / grouped["loans"]).where(grouped["loans"] > 0, 0.0)
    grouped["principal_cr"] = grouped["principal_inr"] / 1e7
    grouped["avg_ticket_l"] = (grouped["principal_inr"] / grouped["loans"] / 1e5).where(grouped["loans"] > 0, 0.0)
    grouped["avg_interest_rate"] = (grouped["interest_sum"] / grouped["loans"]).where(grouped["loans"] > 0, 0.0)
    if has_exact_ead:
        grouped["default_exposure_cr"] = grouped["default_principal_inr"] / 1e7
    else:
        grouped["default_exposure_cr"] = grouped["principal_cr"] * grouped["default_rate"]
    return grouped.drop(columns=["interest_sum"])


def ordered_values(df: pd.DataFrame, col: str) -> list[str]:
    present = sorted(df[col].dropna().astype(str).unique().tolist())
    if col == "income_band":
        return [b for b in INCOME_ORDER if b in present] + [b for b in present if b not in INCOME_ORDER]
    if col == "delinquency_bucket":
        return [b for b in DELINQUENCY_BUCKET_ORDER if b in present] + [
            b for b in present if b not in DELINQUENCY_BUCKET_ORDER
        ]
    return present


def risk_tier_label(rate: float, baseline: float) -> str:
    if baseline <= 0:
        return "Normal"
    if rate >= baseline * 1.25:
        return "High risk"
    if rate >= baseline * 1.05:
        return "Elevated"
    if rate <= baseline * 0.85:
        return "Low risk"
    return "Moderate"


# ---------------------------------------------------------------------------
# Altair chart builders
# ---------------------------------------------------------------------------
def style_altair_chart(chart: alt.Chart, dark: bool) -> alt.Chart:
    text_color = "#E2E8F0" if dark else "#1F2937"
    grid_color = "#263143" if dark else GRID_GRAY
    return (
        chart.configure(background="transparent")
        .configure_view(stroke=None)
        .configure_axis(
            labelColor=text_color,
            titleColor=text_color,
            gridColor=grid_color,
            domainColor=grid_color,
            tickColor=grid_color,
        )
        .configure_legend(labelColor=text_color, titleColor=text_color)
    )


def render_theme_and_wallpaper(dark: bool) -> None:
    if dark:
        header_bg = "rgba(11, 17, 30, 0.80)"
        card_bg = "rgba(17, 24, 39, 0.88)"
        card_border = "#283244"
        main_text = "#F1F5F9"
        muted_text = "#94A3B8"
        wallpaper_bg = (
            "radial-gradient(circle at 12% 18%, rgba(39, 147, 110, 0.16), transparent 36%),"
            "radial-gradient(circle at 86% 16%, rgba(226, 26, 50, 0.15), transparent 34%),"
            "radial-gradient(circle at 52% 85%, rgba(59, 130, 246, 0.14), transparent 42%),"
            "linear-gradient(135deg, #090E1A 0%, #111827 52%, #19101A 100%)"
        )
        grid_line = "rgba(148, 163, 184, 0.05)"
        coin_green = "color: #4ADE80; background: rgba(34, 197, 94, 0.14); border-color: rgba(74, 222, 128, 0.30);"
        coin_red = "color: #FB7185; background: rgba(244, 63, 94, 0.14); border-color: rgba(251, 113, 133, 0.28);"
        coin_navy = "color: #93C5FD; background: rgba(59, 130, 246, 0.14); border-color: rgba(147, 197, 253, 0.28);"
        note_style = "color: #CBD5E1; background: rgba(15, 23, 42, 0.72); border-color: rgba(148, 163, 184, 0.28);"
        dark_overrides = f"""
          [data-testid="stMain"],
          [data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3,
          [data-testid="stMain"] p, [data-testid="stMain"] label,
          [data-testid="stMetricLabel"] p, [data-testid="stMetricValue"] {{
            color: {main_text} !important;
          }}
          [data-testid="stCaptionContainer"] p {{
            color: {muted_text} !important;
          }}
          [data-testid="stTabs"] button[role="tab"] {{
            color: {muted_text} !important;
          }}
          [data-testid="stTabs"] button[role="tab"][aria-selected="true"] {{
            color: #FFFFFF !important;
          }}
          [data-testid="stSelectbox"] div[data-baseweb="select"] > div,
          [data-testid="stDownloadButton"] button {{
            background-color: #1E293B !important;
            color: {main_text} !important;
            border-color: {card_border} !important;
          }}
        """
    else:
        header_bg = "rgba(243, 246, 250, 0.72)"
        card_bg = "rgba(255, 255, 255, 0.92)"
        card_border = "#DDE1E7"
        wallpaper_bg = (
            "radial-gradient(circle at 12% 18%, rgba(39, 147, 110, 0.10), transparent 36%),"
            "radial-gradient(circle at 86% 16%, rgba(201, 0, 27, 0.08), transparent 34%),"
            "radial-gradient(circle at 52% 85%, rgba(50, 93, 136, 0.10), transparent 42%),"
            "linear-gradient(135deg, #EEF3F9 0%, #F7F9FC 50%, #FBF2F4 100%)"
        )
        grid_line = "rgba(30, 58, 95, 0.025)"
        coin_green = "color: #1F7A5A; background: rgba(39, 147, 110, 0.11); border-color: rgba(39, 147, 110, 0.24);"
        coin_red = "color: #B00018; background: rgba(201, 0, 27, 0.09); border-color: rgba(201, 0, 27, 0.22);"
        coin_navy = "color: #1E3A5F; background: rgba(30, 58, 95, 0.09); border-color: rgba(30, 58, 95, 0.20);"
        note_style = "color: #1E3A5F; background: rgba(255, 255, 255, 0.62); border-color: rgba(50, 93, 136, 0.28);"
        dark_overrides = ""

    st.html(
        f"""
        <style>
          [data-testid="stAppViewContainer"],
          [data-testid="stMain"] {{
            background: transparent !important;
          }}
          [data-testid="stHeader"] {{
            background: transparent !important;
          }}
          [data-testid="stMainBlockContainer"] {{
            position: relative;
            z-index: 1;
            padding: 3.1rem 1.4rem 1.2rem 1.4rem !important;
            max-width: 100% !important;
          }}
          [data-testid="stMainBlockContainer"] h1 {{
            font-size: 1.55rem !important;
            padding: 0 !important;
            margin: 0 !important;
            line-height: 1.15 !important;
          }}
          [data-testid="stMainBlockContainer"] h3 {{
            font-size: 0.96rem !important;
            padding: 0 !important;
            margin: 0 0 0.25rem 0 !important;
          }}
          [data-testid="stVerticalBlock"] {{
            gap: 0.45rem !important;
          }}
          [data-testid="stVerticalBlockBorderWrapper"],
          [data-testid="stMetric"] {{
            background: {card_bg} !important;
            border-color: {card_border} !important;
            backdrop-filter: blur(6px);
          }}
          [data-testid="stMetric"] {{
            padding: 8px 12px !important;
          }}
          {dark_overrides}
          .money-bg-wallpaper {{
            position: fixed;
            inset: 0;
            z-index: 0;
            pointer-events: none;
            overflow: hidden;
            background: {wallpaper_bg};
          }}
          .money-bg-grid {{
            position: absolute;
            inset: -50%;
            background-image:
              repeating-linear-gradient(
                -25deg,
                {grid_line} 0px,
                {grid_line} 1px,
                transparent 1px,
                transparent 46px
              );
            animation: bg-grid-drift 26s linear infinite;
          }}
          .bg-money-item {{
            position: absolute;
            bottom: -80px;
            user-select: none;
            font-weight: 700;
            opacity: 0;
            animation: bg-money-float linear infinite;
          }}
          .bg-coin {{
            width: 34px;
            height: 34px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 16px;
            border: 1.5px solid;
            box-shadow: 0 2px 10px rgba(0, 0, 0, 0.08);
            {coin_green}
          }}
          .bg-coin.red {{ {coin_red} }}
          .bg-coin.navy {{ {coin_navy} }}
          .bg-note {{
            padding: 4px 11px;
            border-radius: 6px;
            font-size: 12px;
            letter-spacing: 0.04em;
            border: 1px dashed;
            {note_style}
          }}
          .m1  {{ left: 6%;  animation-duration: 16s; animation-delay: 0s;   transform: scale(0.9); }}
          .m2  {{ left: 15%; animation-duration: 21s; animation-delay: -5s;  transform: scale(1.1); }}
          .m3  {{ left: 24%; animation-duration: 18s; animation-delay: -9s;  transform: scale(0.85); }}
          .m4  {{ left: 34%; animation-duration: 24s; animation-delay: -3s;  transform: scale(1.0); }}
          .m5  {{ left: 45%; animation-duration: 17s; animation-delay: -11s; transform: scale(1.15); }}
          .m6  {{ left: 56%; animation-duration: 22s; animation-delay: -7s;  transform: scale(0.9); }}
          .m7  {{ left: 66%; animation-duration: 19s; animation-delay: -14s; transform: scale(1.05); }}
          .m8  {{ left: 76%; animation-duration: 23s; animation-delay: -4s;  transform: scale(0.95); }}
          .m9  {{ left: 85%; animation-duration: 16s; animation-delay: -8s;  transform: scale(1.1); }}
          .m10 {{ left: 93%; animation-duration: 20s; animation-delay: -12s; transform: scale(0.85); }}
          .m11 {{ left: 29%; animation-duration: 25s; animation-delay: -16s; transform: scale(0.95); }}
          .m12 {{ left: 71%; animation-duration: 20s; animation-delay: -1s;  transform: scale(1.0); }}

          @keyframes bg-money-float {{
            0%   {{ transform: translateY(0) translateX(0) rotate(0deg); opacity: 0; }}
            12%  {{ opacity: 0.72; }}
            50%  {{ transform: translateY(-55vh) translateX(24px) rotate(10deg); opacity: 0.58; }}
            88%  {{ opacity: 0.68; }}
            100% {{ transform: translateY(-115vh) translateX(-18px) rotate(-8deg); opacity: 0; }}
          }}
          @keyframes bg-grid-drift {{
            0%   {{ transform: translate3d(0, 0, 0); }}
            100% {{ transform: translate3d(46px, 46px, 0); }}
          }}
          @media (prefers-reduced-motion: reduce) {{
            .money-bg-grid,
            .bg-money-item {{
              animation: none !important;
            }}
            .bg-money-item {{
              opacity: 0.25;
              bottom: 22%;
            }}
          }}
        </style>
        <div class="money-bg-wallpaper" aria-hidden="true">
          <div class="money-bg-grid"></div>
          <div class="bg-money-item bg-coin m1">₹</div>
          <div class="bg-money-item bg-note m2">₹ •••</div>
          <div class="bg-money-item bg-coin navy m3">₹</div>
          <div class="bg-money-item bg-coin red m4">₹</div>
          <div class="bg-money-item bg-note m5">₹ INR</div>
          <div class="bg-money-item bg-coin m6">₹</div>
          <div class="bg-money-item bg-coin navy m7">₹</div>
          <div class="bg-money-item bg-note m8">₹ •••</div>
          <div class="bg-money-item bg-coin red m9">₹</div>
          <div class="bg-money-item bg-coin m10">₹</div>
          <div class="bg-money-item bg-note m11">₹ INR</div>
          <div class="bg-money-item bg-coin navy m12">₹</div>
        </div>
        """
    )


def default_rate_bar_chart(
    summary: pd.DataFrame,
    category_col: str,
    category_title: str,
    baseline_rate: float,
    sort_order: list[str] | str = "-x",
    horizontal: bool = True,
    height: int = 270,
    bar_color: str = SLATE_BLUE,
    dark: bool = False,
) -> alt.Chart:
    data = summary.copy()
    data["above_avg"] = data["default_rate"] > baseline_rate
    tooltip = [
        alt.Tooltip(f"{category_col}:N", title=category_title),
        alt.Tooltip("loans:Q", title="Loans", format=","),
        alt.Tooltip("defaults:Q", title="Defaults", format=","),
        alt.Tooltip("default_rate:Q", title="Default rate", format=".2%"),
        alt.Tooltip("principal_cr:Q", title="Exposure (₹ Cr)", format=",.2f"),
        alt.Tooltip("avg_interest_rate:Q", title="Avg. interest rate (%)", format=".2f"),
    ]
    color_enc = alt.condition(
        alt.datum.above_avg,
        alt.value(PRIMARY_RED),
        alt.value(bar_color),
    )

    label_text_color = "#E2E8F0" if dark else "#1F2937"
    rule_color = "#93C5FD" if dark else NAVY

    if horizontal:
        y_enc = alt.Y(f"{category_col}:N", title=None, sort=sort_order, axis=alt.Axis(labelLimit=160))
        x_enc = alt.X(
            "default_rate:Q",
            title="Observed default rate",
            axis=alt.Axis(format="%"),
            scale=alt.Scale(domain=[0, max(float(data["default_rate"].max()), baseline_rate, 0.01) * 1.22]),
        )
        bars = alt.Chart(data).mark_bar(cornerRadiusEnd=4, size=24).encode(
            y=y_enc, x=x_enc, color=color_enc, tooltip=tooltip
        )
        labels = alt.Chart(data).mark_text(align="left", dx=5, fontSize=11, color=label_text_color).encode(
            y=y_enc,
            x="default_rate:Q",
            text=alt.Text("default_rate:Q", format=".1%"),
        )
        avg_rule = alt.Chart(pd.DataFrame({"avg": [baseline_rate]})).mark_rule(
            color=rule_color, strokeDash=[4, 4], strokeWidth=1.5
        ).encode(x="avg:Q")
    else:
        x_enc = alt.X(f"{category_col}:N", title=None, sort=sort_order, axis=alt.Axis(labelAngle=0))
        y_enc = alt.Y(
            "default_rate:Q",
            title="Observed default rate",
            axis=alt.Axis(format="%"),
            scale=alt.Scale(domain=[0, max(float(data["default_rate"].max()), baseline_rate, 0.01) * 1.22]),
        )
        bars = alt.Chart(data).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, size=34).encode(
            x=x_enc, y=y_enc, color=color_enc, tooltip=tooltip
        )
        labels = alt.Chart(data).mark_text(dy=-8, fontSize=11, color=label_text_color).encode(
            x=x_enc,
            y="default_rate:Q",
            text=alt.Text("default_rate:Q", format=".1%"),
        )
        avg_rule = alt.Chart(pd.DataFrame({"avg": [baseline_rate]})).mark_rule(
            color=rule_color, strokeDash=[4, 4], strokeWidth=1.5
        ).encode(y="avg:Q")

    return style_altair_chart((bars + avg_rule + labels).properties(height=height), dark)


# ---------------------------------------------------------------------------
# Load data
# ---------------------------------------------------------------------------
full_df, data_source_label, has_exact_ead = load_credit_data()
min_date = full_df["disbursal_date"].min().date()
max_date = full_df["disbursal_date"].max().date()

loan_type_options = ordered_values(full_df, "loan_type")
income_options = ordered_values(full_df, "income_band")
segment_options = ordered_values(full_df, "segment")
min_delinq = int(full_df["delinquency_count"].min())
max_delinq = int(full_df["delinquency_count"].max())

# ---------------------------------------------------------------------------
# Filter defaults & reset callback
# ---------------------------------------------------------------------------
def reset_filters() -> None:
    st.session_state["f_dates"] = (min_date, max_date)
    st.session_state["f_loan_types"] = loan_type_options
    st.session_state["f_income"] = income_options
    st.session_state["f_segments"] = segment_options
    st.session_state["f_delinq"] = (min_delinq, max_delinq)
    st.session_state["f_exclude_post_churn"] = True


if "f_dates" not in st.session_state:
    reset_filters()

# ---------------------------------------------------------------------------
# Sidebar filters
# ---------------------------------------------------------------------------
with st.sidebar:
    dark_mode = st.toggle(
        "Dark mode",
        value=False,
        key="dark_mode",
        help="Switch between normal (light) mode and dark mode.",
    )
    st.markdown("### Portfolio filters")

    date_selection = st.date_input(
        "Disbursal date range",
        min_value=min_date,
        max_value=max_date,
        key="f_dates",
    )
    if isinstance(date_selection, (list, tuple)) and len(date_selection) == 2:
        start_date, end_date = date_selection
    elif isinstance(date_selection, (list, tuple)) and len(date_selection) == 1:
        start_date, end_date = date_selection[0], max_date
    else:
        start_date, end_date = date_selection, date_selection

    selected_loans = st.multiselect(
        "Loan type",
        options=loan_type_options,
        key="f_loan_types",
    )
    selected_income = st.multiselect(
        "Income band",
        options=income_options,
        key="f_income",
    )
    selected_segments = st.multiselect(
        "Customer segment",
        options=segment_options,
        key="f_segments",
    )
    delinq_range = st.slider(
        "Delinquency count",
        min_value=min_delinq,
        max_value=max_delinq,
        key="f_delinq",
    )
    exclude_post_churn = st.toggle(
        "Exclude post-churn loans",
        key="f_exclude_post_churn",
        help="Excludes loans disbursed after a customer's churn_date (flagged by sql/03_loans_after_churn.sql).",
    )

    st.button(
        "Reset all filters",
        on_click=reset_filters,
        icon=":material/restart_alt:",
        width="stretch",
    )

    st.caption(f"Source: {data_source_label}")
    st.caption(
        "Classroom project using synthetic retail banking data. "
        "Not real HDFC Bank data or individual credit predictions."
    )

render_theme_and_wallpaper(dark_mode)

# ---------------------------------------------------------------------------
# Apply filters outside the cached loader
# ---------------------------------------------------------------------------
base_mask = (
    (full_df["disbursal_date"].dt.date >= start_date)
    & (full_df["disbursal_date"].dt.date <= end_date)
    & (full_df["loan_type"].isin(selected_loans))
    & (full_df["income_band"].isin(selected_income))
    & (full_df["segment"].isin(selected_segments))
    & (full_df["delinquency_count"].between(delinq_range[0], delinq_range[1]))
)
cohort_with_post_churn = full_df.loc[base_mask].copy()
filtered_df = (
    cohort_with_post_churn.loc[~cohort_with_post_churn["after_churn"]].copy()
    if exclude_post_churn
    else cohort_with_post_churn
)

post_churn_excluded_count = int(
    cohort_with_post_churn.loc[cohort_with_post_churn["after_churn"], "loan_count"].sum()
)

baseline_df = full_df.loc[~full_df["after_churn"]] if exclude_post_churn else full_df
baseline_metrics = compute_portfolio_metrics(baseline_df, has_exact_ead)
filtered_metrics = compute_portfolio_metrics(filtered_df, has_exact_ead)

# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------
header_logo, header_title, header_meta = st.columns([0.06, 0.72, 0.22], vertical_alignment="center")
with header_logo:
    if HEADER_LOGO_PATH.is_file():
        st.image(str(HEADER_LOGO_PATH), width=46)
with header_title:
    st.title("Credit risk dashboard")
    st.caption(
        "HDFC retail banking synthetic portfolio — observed loan default rates, exposure concentration, and delinquency risk"
    )
with header_meta:
    st.badge(
        f"As of {max_date.strftime('%d %b %Y')}",
        icon=":material/calendar_today:",
        color="blue",
    )
    if exclude_post_churn and post_churn_excluded_count > 0:
        st.caption(f"{post_churn_excluded_count:,} post-churn loans excluded")
    elif not exclude_post_churn and post_churn_excluded_count > 0:
        st.caption(f"Includes {post_churn_excluded_count:,} post-churn loans")

if filtered_df.empty:
    st.warning(
        "No loans match the selected filters. Adjust the sidebar filters or click **Reset all filters**.",
        icon=":material/filter_list_off:",
    )
    st.stop()

# ---------------------------------------------------------------------------
# KPI row with quarterly sparklines
# ---------------------------------------------------------------------------
quarterly = aggregate_group(filtered_df, ["quarter"], has_exact_ead).sort_values("quarter")
loan_spark = quarterly["loans"].tolist()
rate_spark = [round(v * 100, 2) for v in quarterly["default_rate"].tolist()]
exposure_spark = [round(v, 2) for v in quarterly["principal_cr"].tolist()]

rate_delta_pp = (filtered_metrics["default_rate"] - baseline_metrics["default_rate"]) * 100
rate_delta_label = f"{rate_delta_pp:+.2f} pp vs baseline" if abs(rate_delta_pp) >= 0.005 else "Matches baseline"

with st.container(horizontal=True):
    st.metric(
        "Total loans",
        f"{filtered_metrics['loans']:,}",
        f"{filtered_metrics['loans'] / max(baseline_metrics['loans'], 1):.0%} of portfolio",
        border=True,
        chart_data=loan_spark if len(loan_spark) > 1 else None,
        chart_type="bar",
    )
    st.metric(
        "Defaulted loans",
        f"{filtered_metrics['defaults']:,}",
        f"{filtered_metrics['default_rate']:.1%} default rate",
        delta_color="off",
        border=True,
    )
    st.metric(
        "Observed default rate",
        f"{filtered_metrics['default_rate']:.2%}",
        rate_delta_label,
        delta_color="inverse",
        border=True,
        chart_data=rate_spark if len(rate_spark) > 1 else None,
        chart_type="line",
    )
    st.metric(
        "Principal exposure",
        format_inr_crores(filtered_metrics["principal"]),
        f"Avg {format_inr_lakhs(filtered_metrics['avg_ticket'])} / loan",
        delta_color="off",
        border=True,
        chart_data=exposure_spark if len(exposure_spark) > 1 else None,
        chart_type="line",
    )
    st.metric(
        "Defaulted exposure" if has_exact_ead else "Est. defaulted exposure",
        format_inr_crores(filtered_metrics["default_exposure"]),
        f"Avg rate {filtered_metrics['avg_interest']:.2f}% p.a.",
        delta_color="off",
        border=True,
        help=(
            "Exact sum of principal for default_flag = 1 loans."
            if has_exact_ead
            else "Estimated from total exposure × default rate when running from the published summary CSV."
        ),
    )

# Dynamic key takeaway banner
by_loan = aggregate_group(filtered_df, ["loan_type"], has_exact_ead)
by_income = aggregate_group(filtered_df, ["income_band"], has_exact_ead)
by_segment = aggregate_group(filtered_df, ["segment"], has_exact_ead)
by_delinq = aggregate_group(filtered_df, ["delinquency_count"], has_exact_ead).sort_values("delinquency_count")

top_loan = by_loan.sort_values("default_rate", ascending=False).iloc[0]
top_income = by_income.sort_values("default_rate", ascending=False).iloc[0]
top_seg = by_segment.sort_values("default_rate", ascending=False).iloc[0]
clean_row = by_delinq.loc[by_delinq["delinquency_count"] == 0]
high_delinq_row = by_delinq.loc[by_delinq["delinquency_count"] >= 4]
delinq_note = ""
if not clean_row.empty and not high_delinq_row.empty:
    clean_rate = float(clean_row["default_rate"].iloc[0])
    hi_loans = int(high_delinq_row["loans"].sum())
    hi_defs = int(high_delinq_row["defaults"].sum())
    hi_rate = hi_defs / hi_loans if hi_loans > 0 else 0.0
    delinq_note = f" Delinquency 4+ defaults at **{hi_rate:.1%}** vs **{clean_rate:.1%}** for clean loans."

st.caption(
    f":material/lightbulb: **Key highlights:** Highest default rate by loan type is "
    f"**{top_loan['loan_type']}** ({top_loan['default_rate']:.1%}), by income band is "
    f"**{top_income['income_band']}** ({top_income['default_rate']:.1%}), and by segment is "
    f"**{top_seg['segment']}** ({top_seg['default_rate']:.1%}).{delinq_note}"
)

# ---------------------------------------------------------------------------
# Animated money-flow strip (pure CSS + HTML, zero JS, reduced-motion safe)
# ---------------------------------------------------------------------------
total_exp = max(filtered_metrics["principal"], 0.0)
def_exp = min(max(filtered_metrics["default_exposure"], 0.0), total_exp)
perf_exp = max(total_exp - def_exp, 0.0)
def_share = (def_exp / total_exp * 100.0) if total_exp > 0 else 0.0
perf_share = 100.0 - def_share

exp_label = html.escape(format_inr_crores(total_exp))
perf_label = html.escape(format_inr_crores(perf_exp))
def_label = html.escape(format_inr_crores(def_exp))
def_title = "Defaulted exposure" if has_exact_ead else "Est. defaulted exposure"

mf_card_bg = "rgba(17, 24, 39, 0.90)" if dark_mode else "#FFFFFF"
mf_card_border = "#283244" if dark_mode else "#DDE1E7"
mf_title_color = "#CBD5E1" if dark_mode else "#475467"
mf_node_bg = "#0F172A" if dark_mode else "#F8FAFC"
mf_node_border = "#263143" if dark_mode else "#E2E8F0"
mf_label_color = "#94A3B8" if dark_mode else "#64748B"
mf_value_color = "#F8FAFC" if dark_mode else "#0F172A"
mf_sub_color = "#CBD5E1" if dark_mode else "#475467"
mf_track_bg = "#1E293B" if dark_mode else "#EEF2F6"
mf_track_border = "#334155" if dark_mode else "#E2E8F0"

st.html(
    f"""
    <style>
      .money-flow-card {{
        background: {mf_card_bg};
        border: 1px solid {mf_card_border};
        border-radius: 10px;
        padding: 8px 14px;
        margin: 2px 0;
        box-shadow: 0 1px 3px rgba(16, 24, 40, 0.04);
      }}
      .money-flow-title {{
        font-size: 11px;
        font-weight: 600;
        letter-spacing: 0.04em;
        text-transform: uppercase;
        color: {mf_title_color};
        margin-bottom: 6px;
      }}
      .money-flow-grid {{
        display: grid;
        grid-template-columns: minmax(150px, 1fr) minmax(180px, 1.8fr) minmax(180px, 1.2fr);
        gap: 10px;
        align-items: center;
      }}
      .mf-node {{
        background: {mf_node_bg};
        border: 1px solid {mf_node_border};
        border-radius: 8px;
        padding: 6px 10px;
      }}
      .mf-node.source {{
        border-left: 4px solid #3B82F6;
      }}
      .mf-node.perf {{
        border-left: 4px solid #27936E;
        margin-bottom: 5px;
      }}
      .mf-node.risk {{
        border-left: 4px solid #C9001B;
      }}
      .mf-label {{
        font-size: 10px;
        color: {mf_label_color};
        font-weight: 500;
      }}
      .mf-value {{
        font-size: 15px;
        font-weight: 700;
        color: {mf_value_color};
        line-height: 1.2;
      }}
      .mf-sub {{
        font-size: 10px;
        color: {mf_sub_color};
      }}
      .mf-lanes {{
        display: flex;
        flex-direction: column;
        gap: 16px;
        padding: 2px 4px;
      }}
      .mf-lane-wrap {{
        display: flex;
        flex-direction: column;
        gap: 4px;
      }}
      .mf-lane-caption {{
        font-size: 11px;
        font-weight: 600;
        display: flex;
        justify-content: space-between;
      }}
      .mf-lane-caption.perf {{ color: #1F7A5A; }}
      .mf-lane-caption.risk {{ color: #B00018; }}
      .mf-track {{
        position: relative;
        height: 20px;
        border-radius: 999px;
        overflow: hidden;
        background: {mf_track_bg};
        border: 1px solid {mf_track_border};
      }}
      .mf-stream {{
        position: absolute;
        inset: 0;
        background-size: 28px 20px;
        animation: mf-stripe 1.2s linear infinite;
        opacity: 0.45;
      }}
      .mf-stream.perf {{
        background-image: repeating-linear-gradient(
          90deg, transparent 0, transparent 10px, rgba(39, 147, 110, 0.35) 10px, rgba(39, 147, 110, 0.35) 18px
        );
      }}
      .mf-stream.risk {{
        background-image: repeating-linear-gradient(
          90deg, transparent 0, transparent 10px, rgba(201, 0, 27, 0.32) 10px, rgba(201, 0, 27, 0.32) 18px
        );
        animation-duration: 1.5s;
      }}
      .mf-coin {{
        position: absolute;
        top: 2px;
        left: -24px;
        width: 15px;
        height: 15px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 10px;
        font-weight: 800;
        color: #FFFFFF;
        box-shadow: 0 1px 4px rgba(0, 0, 0, 0.22);
        animation: mf-move 2.8s linear infinite;
      }}
      .mf-coin.perf {{
        background: #27936E;
      }}
      .mf-coin.risk {{
        background: #C9001B;
        animation-duration: 3.4s;
      }}
      .mf-coin.d2 {{ animation-delay: 0.93s; }}
      .mf-coin.d3 {{ animation-delay: 1.86s; }}
      .mf-coin.r2 {{ animation-delay: 1.13s; }}
      .mf-coin.r3 {{ animation-delay: 2.26s; }}
      .mf-bar {{
        display: flex;
        height: 6px;
        border-radius: 999px;
        overflow: hidden;
        background: #E2E8F0;
        margin-top: 12px;
      }}
      .mf-bar-perf {{
        background: #27936E;
        transition: width 0.45s ease;
      }}
      .mf-bar-risk {{
        background: #C9001B;
        transition: width 0.45s ease;
      }}
      @keyframes mf-move {{
        0%   {{ left: -20px; opacity: 0; transform: scale(0.88); }}
        10%  {{ opacity: 1; transform: scale(1); }}
        88%  {{ opacity: 1; transform: scale(1); }}
        100% {{ left: calc(100% + 4px); opacity: 0; transform: scale(0.88); }}
      }}
      @keyframes mf-stripe {{
        0%   {{ background-position: 0 0; }}
        100% {{ background-position: 28px 0; }}
      }}
      @media (max-width: 768px) {{
        .money-flow-grid {{
          grid-template-columns: 1fr;
        }}
      }}
      @media (prefers-reduced-motion: reduce) {{
        .mf-stream, .mf-coin {{
          animation: none !important;
        }}
        .mf-coin.d1, .mf-coin.r1 {{
          left: 48%;
          opacity: 1;
        }}
        .mf-coin.d2, .mf-coin.d3, .mf-coin.r2, .mf-coin.r3 {{
          display: none;
        }}
      }}
    </style>
    <div class="money-flow-card">
      <div class="money-flow-title">Capital &amp; exposure flow</div>
      <div class="money-flow-grid">
        <div class="mf-node source">
          <div class="mf-label">Total disbursed principal</div>
          <div class="mf-value">{exp_label}</div>
          <div class="mf-sub">{filtered_metrics['loans']:,} filtered loans</div>
        </div>
        <div class="mf-lanes">
          <div class="mf-lane-wrap">
            <div class="mf-lane-caption perf">
              <span>Performing flow</span>
              <span>{perf_share:.1f}% of exposure</span>
            </div>
            <div class="mf-track">
              <div class="mf-stream perf"></div>
              <span class="mf-coin perf d1">₹</span>
              <span class="mf-coin perf d2">₹</span>
              <span class="mf-coin perf d3">₹</span>
            </div>
          </div>
          <div class="mf-lane-wrap">
            <div class="mf-lane-caption risk">
              <span>Default-flagged flow</span>
              <span>{def_share:.1f}% of exposure</span>
            </div>
            <div class="mf-track">
              <div class="mf-stream risk"></div>
              <span class="mf-coin risk r1">₹</span>
              <span class="mf-coin risk r2">₹</span>
              <span class="mf-coin risk r3">₹</span>
            </div>
          </div>
        </div>
        <div>
          <div class="mf-node perf">
            <div class="mf-label">Performing exposure</div>
            <div class="mf-value">{perf_label}</div>
            <div class="mf-sub">{filtered_metrics['loans'] - filtered_metrics['defaults']:,} active / repaid loans</div>
          </div>
          <div class="mf-node risk">
            <div class="mf-label">{html.escape(def_title)}</div>
            <div class="mf-value">{def_label}</div>
            <div class="mf-sub">{filtered_metrics['defaults']:,} default-flagged loans</div>
          </div>
        </div>
      </div>
      <div class="mf-bar" aria-label="Exposure split bar">
        <div class="mf-bar-perf" style="width: {perf_share:.2f}%;"></div>
        <div class="mf-bar-risk" style="width: {def_share:.2f}%;"></div>
      </div>
    </div>
    """
)

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab_overview, tab_analysis = st.tabs(
    [
        ":material/dashboard: Overview",
        ":material/analytics: Risk analysis",
    ]
)

# =========================== TAB 1: OVERVIEW ===============================
with tab_overview:
    baseline_rate = filtered_metrics["default_rate"]
    ov_c1, ov_c2, ov_c3, ov_c4 = st.columns(4)
    with ov_c1:
        with st.container(border=True):
            st.subheader("By loan type")
            st.altair_chart(
                default_rate_bar_chart(
                    by_loan,
                    "loan_type",
                    "Loan type",
                    baseline_rate,
                    sort_order="-x",
                    horizontal=True,
                    height=175,
                    dark=dark_mode,
                ),
                width="stretch",
            )
    with ov_c2:
        with st.container(border=True):
            st.subheader("By income band")
            st.altair_chart(
                default_rate_bar_chart(
                    by_income,
                    "income_band",
                    "Income band",
                    baseline_rate,
                    sort_order=INCOME_ORDER,
                    horizontal=False,
                    height=175,
                    dark=dark_mode,
                ),
                width="stretch",
            )
    with ov_c3:
        with st.container(border=True):
            st.subheader("By delinquency")
            delinq_chart_data = by_delinq.copy()
            delinq_chart_data["delinquency_label"] = delinq_chart_data["delinquency_count"].astype(str)
            delinq_line = alt.Chart(delinq_chart_data).mark_line(
                color=PRIMARY_RED, strokeWidth=2.5, point=alt.OverlayMarkDef(color=PRIMARY_RED, size=55)
            ).encode(
                x=alt.X("delinquency_label:N", title="Delinquencies", sort=None, axis=alt.Axis(labelAngle=0)),
                y=alt.Y(
                    "default_rate:Q",
                    title="Default rate",
                    axis=alt.Axis(format="%", gridColor=GRID_GRAY),
                    scale=alt.Scale(zero=True),
                ),
                tooltip=[
                    alt.Tooltip("delinquency_count:Q", title="Delinquencies"),
                    alt.Tooltip("loans:Q", title="Loans", format=","),
                    alt.Tooltip("defaults:Q", title="Defaults", format=","),
                    alt.Tooltip("default_rate:Q", title="Default rate", format=".2%"),
                    alt.Tooltip("principal_cr:Q", title="Exposure (₹ Cr)", format=",.2f"),
                ],
            )
            chart_label_color = "#E2E8F0" if dark_mode else "#1F2937"
            chart_rule_color = "#93C5FD" if dark_mode else NAVY
            delinq_labels = alt.Chart(delinq_chart_data).mark_text(dy=-10, fontSize=10, color=chart_label_color).encode(
                x=alt.X("delinquency_label:N", sort=None),
                y="default_rate:Q",
                text=alt.Text("default_rate:Q", format=".1%"),
            )
            avg_rule = alt.Chart(pd.DataFrame({"avg": [baseline_rate]})).mark_rule(
                color=chart_rule_color, strokeDash=[4, 4], strokeWidth=1.5
            ).encode(y="avg:Q")
            st.altair_chart(
                style_altair_chart((delinq_line + avg_rule + delinq_labels).properties(height=175), dark_mode),
                width="stretch",
            )
    with ov_c4:
        with st.container(border=True):
            st.subheader("By customer segment")
            st.altair_chart(
                default_rate_bar_chart(
                    by_segment,
                    "segment",
                    "Customer segment",
                    baseline_rate,
                    sort_order="-x",
                    horizontal=True,
                    height=175,
                    dark=dark_mode,
                ),
                width="stretch",
            )

    with st.container(border=True):
        trend_col_title, trend_col_ctrl = st.columns([0.40, 0.60], vertical_alignment="center")
        with trend_col_title:
            st.subheader("Quarterly portfolio trend")
        with trend_col_ctrl:
            trend_metric = st.segmented_control(
                "Trend metric",
                options=["Default rate", "Loan volume", "Exposure (₹ Cr)", "Defaulted exposure (₹ Cr)"],
                default="Default rate",
                label_visibility="collapsed",
                key="overview_trend_metric",
            ) or "Default rate"

        metric_map = {
            "Default rate": ("default_rate", "Default rate", "%", PRIMARY_RED, "line"),
            "Loan volume": ("loans", "Loans disbursed", ",", SLATE_BLUE, "bar"),
            "Exposure (₹ Cr)": ("principal_cr", "Principal exposure (₹ Cr)", ",.1f", TEAL, "area"),
            "Defaulted exposure (₹ Cr)": ("default_exposure_cr", "Defaulted exposure (₹ Cr)", ",.2f", AMBER, "bar"),
        }
        y_col, y_title, y_fmt, m_color, mark_kind = metric_map[trend_metric]
        q_base = alt.Chart(quarterly).encode(
            x=alt.X("quarter:N", title=None, sort=None, axis=alt.Axis(labelAngle=-30)),
            y=alt.Y(f"{y_col}:Q", title=y_title, axis=alt.Axis(format=y_fmt, gridColor=GRID_GRAY)),
            tooltip=[
                alt.Tooltip("quarter:N", title="Quarter"),
                alt.Tooltip("loans:Q", title="Loans", format=","),
                alt.Tooltip("defaults:Q", title="Defaults", format=","),
                alt.Tooltip("default_rate:Q", title="Default rate", format=".2%"),
                alt.Tooltip("principal_cr:Q", title="Exposure (₹ Cr)", format=",.2f"),
                alt.Tooltip("default_exposure_cr:Q", title="Defaulted exposure (₹ Cr)", format=",.2f"),
            ],
        )
        if mark_kind == "line":
            trend_chart = q_base.mark_line(
                color=m_color, strokeWidth=2.5, point=alt.OverlayMarkDef(color=m_color, size=45)
            )
            trend_chart = trend_chart + alt.Chart(pd.DataFrame({"avg": [baseline_rate]})).mark_rule(
                color=chart_rule_color, strokeDash=[4, 4], strokeWidth=1.4
            ).encode(y="avg:Q")
        elif mark_kind == "area":
            trend_chart = q_base.mark_area(
                line={"color": m_color, "strokeWidth": 2},
                color=alt.Gradient(
                    gradient="linear",
                    stops=[
                        alt.GradientStop(color="#111827" if dark_mode else "#FFFFFF", offset=0),
                        alt.GradientStop(color=m_color, offset=1),
                    ],
                    x1=1, x2=1, y1=1, y2=0,
                ),
                opacity=0.35,
            )
        else:
            trend_chart = q_base.mark_bar(color=m_color, cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
        st.altair_chart(style_altair_chart(trend_chart.properties(height=165), dark_mode), width="stretch")

# =========================== TAB 2: RISK ANALYSIS ==========================
with tab_analysis:
    dim_options = {
        "Loan type": "loan_type",
        "Income band": "income_band",
        "Customer segment": "segment",
        "Delinquency bucket": "delinquency_bucket",
    }

    ra_c1, ra_c2, ra_c3 = st.columns([1.25, 1.0, 0.95])
    with ra_c1:
        with st.container(border=True):
            st.subheader("Risk concentration heatmap")
            hm_c1, hm_c2, hm_c3 = st.columns(3)
            with hm_c1:
                row_label = st.selectbox("Rows", list(dim_options.keys()), index=0, key="hm_row", label_visibility="collapsed")
            with hm_c2:
                col_choices = [k for k in dim_options.keys() if k != row_label]
                col_label = st.selectbox("Columns", col_choices, index=0, key="hm_col", label_visibility="collapsed")
            with hm_c3:
                hm_metric_label = st.selectbox(
                    "Cell value",
                    ["Default rate", "Loan count", "Exposure (₹ Cr)"],
                    index=0,
                    key="hm_metric",
                    label_visibility="collapsed",
                )

            row_col = dim_options[row_label]
            col_col = dim_options[col_label]
            hm_df = aggregate_group(filtered_df, [row_col, col_col], has_exact_ead)
            hm_metric_map = {
                "Default rate": ("default_rate", ".1%", "orangered"),
                "Loan count": ("loans", ",", "blues"),
                "Exposure (₹ Cr)": ("principal_cr", ",.1f", "tealblues"),
            }
            val_col, txt_fmt, color_scheme = hm_metric_map[hm_metric_label]
            max_val = float(hm_df[val_col].max()) if not hm_df.empty else 1.0
            hm_df["text_light"] = hm_df[val_col] >= (max_val * 0.58)

            row_sort = ordered_values(hm_df, row_col) if row_col in ("income_band", "delinquency_bucket") else sorted(hm_df[row_col].unique())
            col_sort = ordered_values(hm_df, col_col) if col_col in ("income_band", "delinquency_bucket") else sorted(hm_df[col_col].unique())

            hm_cell_stroke = "#1E293B" if dark_mode else "#FFFFFF"
            rect = alt.Chart(hm_df).mark_rect(cornerRadius=4, stroke=hm_cell_stroke, strokeWidth=2).encode(
                x=alt.X(f"{col_col}:N", title=None, sort=col_sort, axis=alt.Axis(labelAngle=-20)),
                y=alt.Y(f"{row_col}:N", title=None, sort=row_sort),
                color=alt.Color(f"{val_col}:Q", legend=None, scale=alt.Scale(scheme=color_scheme)),
                tooltip=[
                    alt.Tooltip(f"{row_col}:N", title=row_label),
                    alt.Tooltip(f"{col_col}:N", title=col_label),
                    alt.Tooltip("loans:Q", title="Loans", format=","),
                    alt.Tooltip("defaults:Q", title="Defaults", format=","),
                    alt.Tooltip("default_rate:Q", title="Default rate", format=".2%"),
                    alt.Tooltip("principal_cr:Q", title="Exposure (₹ Cr)", format=",.2f"),
                    alt.Tooltip("avg_interest_rate:Q", title="Avg. interest rate (%)", format=".2f"),
                ],
            )
            hm_text = alt.Chart(hm_df).mark_text(fontSize=10, fontWeight="bold").encode(
                x=alt.X(f"{col_col}:N", sort=col_sort),
                y=alt.Y(f"{row_col}:N", sort=row_sort),
                text=alt.Text(f"{val_col}:Q", format=txt_fmt),
                color=alt.condition(alt.datum.text_light, alt.value("#FFFFFF"), alt.value("#1F2937")),
            )
            st.altair_chart(style_altair_chart((rect + hm_text).properties(height=185), dark_mode), width="stretch")

    with ra_c2:
        with st.container(border=True):
            st.subheader("Exposure vs. default rate")
            scatter_dim_label = st.segmented_control(
                "Bubble group",
                options=["Loan type", "Income band", "Customer segment"],
                default="Loan type",
                label_visibility="collapsed",
                key="scatter_dim",
            ) or "Loan type"
            s_col = dim_options[scatter_dim_label]
            s_df = aggregate_group(filtered_df, [s_col], has_exact_ead)
            bubbles = alt.Chart(s_df).mark_circle(opacity=0.85, stroke="#FFFFFF", strokeWidth=1.5).encode(
                x=alt.X("principal_cr:Q", title="Exposure (₹ Cr)", axis=alt.Axis(gridColor=GRID_GRAY)),
                y=alt.Y("default_rate:Q", title="Default rate", axis=alt.Axis(format="%", gridColor=GRID_GRAY)),
                size=alt.Size("loans:Q", legend=None, scale=alt.Scale(range=[140, 1000])),
                color=alt.Color(f"{s_col}:N", legend=None),
                tooltip=[
                    alt.Tooltip(f"{s_col}:N", title=scatter_dim_label),
                    alt.Tooltip("loans:Q", title="Loans", format=","),
                    alt.Tooltip("defaults:Q", title="Defaults", format=","),
                    alt.Tooltip("default_rate:Q", title="Default rate", format=".2%"),
                    alt.Tooltip("principal_cr:Q", title="Exposure (₹ Cr)", format=",.2f"),
                    alt.Tooltip("avg_ticket_l:Q", title="Avg. ticket (₹ L)", format=",.2f"),
                ],
            )
            b_labels = alt.Chart(s_df).mark_text(dy=-14, fontSize=10, color=chart_label_color).encode(
                x="principal_cr:Q",
                y="default_rate:Q",
                text=f"{s_col}:N",
            )
            avg_y = alt.Chart(pd.DataFrame({"avg": [filtered_metrics["default_rate"]]})).mark_rule(
                color=chart_rule_color, strokeDash=[4, 4]
            ).encode(y="avg:Q")
            st.altair_chart(style_altair_chart((bubbles + avg_y + b_labels).properties(height=185), dark_mode), width="stretch")

    with ra_c3:
        with st.container(border=True):
            st.subheader("Delinquency & post-churn audit")
            db_df = aggregate_group(filtered_df, ["delinquency_bucket"], has_exact_ead)
            db_df["share_of_loans"] = db_df["loans"] / max(filtered_metrics["loans"], 1)
            db_bars = alt.Chart(db_df).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4, size=34, color=SLATE_BLUE).encode(
                x=alt.X("delinquency_bucket:N", title="Delinquency bucket", sort=DELINQUENCY_BUCKET_ORDER, axis=alt.Axis(labelAngle=0)),
                y=alt.Y("default_rate:Q", title="Default rate", axis=alt.Axis(format="%", gridColor=GRID_GRAY)),
                tooltip=[
                    alt.Tooltip("delinquency_bucket:N", title="Bucket"),
                    alt.Tooltip("loans:Q", title="Loans", format=","),
                    alt.Tooltip("share_of_loans:Q", title="Portfolio share", format=".1%"),
                    alt.Tooltip("default_rate:Q", title="Default rate", format=".2%"),
                    alt.Tooltip("avg_interest_rate:Q", title="Avg. interest rate (%)", format=".2f"),
                ],
            )
            db_labels = alt.Chart(db_df).mark_text(dy=-8, fontSize=10, color=chart_label_color).encode(
                x=alt.X("delinquency_bucket:N", sort=DELINQUENCY_BUCKET_ORDER),
                y="default_rate:Q",
                text=alt.Text("default_rate:Q", format=".1%"),
            )
            st.altair_chart(style_altair_chart((db_bars + db_labels).properties(height=165), dark_mode), width="stretch")
            valid_cohort = cohort_with_post_churn.loc[~cohort_with_post_churn["after_churn"]]
            post_churn_cohort = cohort_with_post_churn.loc[cohort_with_post_churn["after_churn"]]
            v_m = compute_portfolio_metrics(valid_cohort, has_exact_ead)
            p_m = compute_portfolio_metrics(post_churn_cohort, has_exact_ead)
            p_rate_str = f"{p_m['default_rate']:.1%}" if p_m["loans"] > 0 else "N/A"
            st.caption(
                f"Post-churn (`sql/03_loans_after_churn.sql`): **{p_m['loans']:,}** flagged ({p_rate_str} default) vs "
                f"**{v_m['loans']:,}** valid ({v_m['default_rate']:.1%})."
            )

    with st.container(border=True):
        exp_top_l, exp_top_m, exp_top_r = st.columns([0.24, 0.58, 0.18], vertical_alignment="center")
        group_map = {
            "Loan type": "loan_type",
            "Income band": "income_band",
            "Customer segment": "segment",
            "Delinquency bucket": "delinquency_bucket",
            "Year": "year",
            "Post-churn flag": "after_churn",
        }
        with exp_top_l:
            st.subheader("Segment explorer")
        with exp_top_m:
            chosen_labels = st.pills(
                "Group portfolio by",
                options=list(group_map.keys()),
                default=["Loan type", "Income band"],
                selection_mode="multi",
                label_visibility="collapsed",
                key="explorer_groupby",
            )
        if not chosen_labels:
            chosen_labels = ["Loan type"]
        group_cols = [group_map[label] for label in chosen_labels]
        table_df = aggregate_group(filtered_df, group_cols, has_exact_ead).copy()
        table_df["risk_tier"] = table_df["default_rate"].apply(
            lambda r: risk_tier_label(float(r), filtered_metrics["default_rate"])
        )
        table_df = table_df.sort_values("default_rate", ascending=False).reset_index(drop=True)

        display_cols = group_cols + [
            "loans",
            "defaults",
            "default_rate",
            "risk_tier",
            "principal_cr",
            "default_exposure_cr",
            "avg_ticket_l",
            "avg_interest_rate",
        ]
        table_df = table_df[display_cols]

        column_config: dict[str, object] = {
            "loan_type": st.column_config.TextColumn("Loan type"),
            "income_band": st.column_config.TextColumn("Income band"),
            "segment": st.column_config.TextColumn("Customer segment"),
            "delinquency_bucket": st.column_config.TextColumn("Delinquency"),
            "year": st.column_config.NumberColumn("Year", format="%d"),
            "after_churn": st.column_config.CheckboxColumn("Post-churn"),
            "loans": st.column_config.NumberColumn("Loans", format="%d"),
            "defaults": st.column_config.NumberColumn("Defaults", format="%d"),
            "default_rate": st.column_config.ProgressColumn(
                "Default rate",
                min_value=0.0,
                max_value=max(float(table_df["default_rate"].max()), 0.25),
                format="percent",
            ),
            "risk_tier": st.column_config.TextColumn("Risk tier"),
            "principal_cr": st.column_config.NumberColumn("Exposure (₹ Cr)", format="₹%.2f Cr"),
            "default_exposure_cr": st.column_config.NumberColumn(
                "Defaulted exp. (₹ Cr)" if has_exact_ead else "Est. default exp.",
                format="₹%.2f Cr",
            ),
            "avg_ticket_l": st.column_config.NumberColumn("Avg. ticket (₹ L)", format="₹%.2f L"),
            "avg_interest_rate": st.column_config.NumberColumn("Avg. rate (%)", format="%.2f%%"),
        }

        csv_bytes = table_df.to_csv(index=False).encode("utf-8")
        with exp_top_r:
            st.download_button(
                label="Export CSV",
                data=csv_bytes,
                file_name="hdfc_credit_risk_summary.csv",
                mime="text/csv",
                icon=":material/download:",
                width="stretch",
            )

        st.dataframe(
            table_df,
            column_config=column_config,
            hide_index=True,
            height=175,
            width="stretch",
        )
