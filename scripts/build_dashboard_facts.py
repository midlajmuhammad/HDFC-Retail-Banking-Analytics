"""Build the identifier-free dashboard facts file from the local training DB."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data" / "raw" / "hdfc.db"
OUTPUT = ROOT / "dashboard" / "data" / "credit_risk_facts.csv"

QUERY = """
SELECT
    l.disbursal_date,
    l.loan_type,
    c.income_band,
    c.segment,
    COALESCE(l.delinquency_count, 0) AS delinquency_count,
    CASE WHEN c.churn_date IS NOT NULL AND l.disbursal_date > c.churn_date
         THEN 1 ELSE 0 END AS after_churn,
    COUNT(*) AS loan_count,
    SUM(COALESCE(l.default_flag, 0)) AS default_count,
    SUM(COALESCE(l.principal_inr, 0)) AS principal_sum,
    SUM(CASE WHEN COALESCE(l.default_flag, 0) = 1
             THEN COALESCE(l.principal_inr, 0) ELSE 0 END) AS default_principal_sum,
    SUM(COALESCE(l.interest_rate, 0)) AS interest_sum
FROM loans AS l
JOIN customers AS c ON c.customer_id = l.customer_id
GROUP BY
    l.disbursal_date, l.loan_type, c.income_band, c.segment,
    COALESCE(l.delinquency_count, 0), after_churn
ORDER BY l.disbursal_date, l.loan_type, c.income_band, c.segment,
         delinquency_count, after_churn
"""


def main() -> None:
    if not SOURCE.is_file():
        raise SystemExit(f"Training database not found: {SOURCE}")
    with sqlite3.connect(f"file:{SOURCE.as_posix()}?mode=ro", uri=True) as connection:
        facts = pd.read_sql_query(QUERY, connection)
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    facts.to_csv(OUTPUT, index=False)
    print(f"Wrote {len(facts):,} anonymized fact groups to {OUTPUT}")


if __name__ == "__main__":
    main()
