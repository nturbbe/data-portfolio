#!/usr/bin/env python3
"""Export dbt mart tables to outputs/marts/*.csv and compute the dashboard
metrics JSON (outputs/dashboard_data.json) plus the reconciliation report
(outputs/reconciliation_report.json).

Every number in the dashboard spec and README comes from these files.
Run from the project root, after `dbt build` in dbt/:
    python3 scripts/export_marts.py
"""

import csv
import json
import os

import duckdb

MARTS = [
    "mart_budget_vs_actual",
    "mart_capital_project_spend",
    "mart_grant_utilization",
    "mart_vendor_payments",
    "mart_fund_balance",
]


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.join(here, "..")
    db_path = os.path.join(root, "dbt", "dev.duckdb")
    out_dir = os.path.join(root, "outputs", "marts")
    os.makedirs(out_dir, exist_ok=True)

    con = duckdb.connect(db_path, read_only=True)
    for mart in MARTS:
        rows = con.execute(f"select * from main_marts.{mart} order by 1").fetchall()
        cols = [d[0] for d in con.description]
        with open(os.path.join(out_dir, f"{mart}.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        print(f"{mart}: {len(rows)} rows -> outputs/marts/{mart}.csv")

    q = con.execute
    budget = q("select sum(adopted_budget_usd), sum(revised_budget_usd), "
               "sum(actual_ytd_usd), sum(variance_usd), "
               "sum(case when variance_flag='OVER_BUDGET' then 1 else 0 end), "
               "sum(case when variance_flag='UNDERSPEND' then 1 else 0 end), "
               "sum(case when variance_flag='ON_TRACK' then 1 else 0 end), "
               "count(*) from main_marts.mart_budget_vs_actual").fetchone()
    capital = q("select sum(total_budget_usd), sum(spent_to_date_usd), "
                "sum(remaining_usd), "
                "sum(case when spend_flag='OVER_BUDGET' then 1 else 0 end), "
                "sum(case when spend_flag='AT_RISK' then 1 else 0 end), "
                "sum(case when spend_flag='COMPLETE' then 1 else 0 end), "
                "count(*) from main_marts.mart_capital_project_spend").fetchone()
    grants = q("select sum(award_amount_usd), sum(drawn_total_usd), "
               "sum(remaining_usd), "
               "sum(case when utilization_flag='OVER_DRAWN' then 1 else 0 end), "
               "count(*) from main_marts.mart_grant_utilization").fetchone()
    vendors = q("select sum(po_total_usd), sum(paid_total_usd), "
                "sum(remaining_usd), sum(overpaid_po_count), "
                "sum(po_count), count(*) "
                "from main_marts.mart_vendor_payments").fetchone()
    funds = q("select sum(beginning_balance_usd), sum(total_revenue_usd), "
              "sum(total_expenditure_usd), sum(ending_balance_usd), "
              "sum(case when reconciliation_flag='RECONCILED' then 1 else 0 end), "
              "count(*) from main_marts.mart_fund_balance").fetchone()
    dept = q("select department_code, sum(revised_budget_usd), "
             "sum(actual_ytd_usd) from main_marts.mart_budget_vs_actual "
             "group by 1 order by 3 desc").fetchall()
    con.close()

    def r(x):
        return round(float(x), 2) if x is not None else None

    dashboard = {
        "fiscal_year": "FY2026",
        "synthetic": True,
        "seed": 42,
        "budget": {
            "budget_lines": int(budget[7]),
            "total_adopted_usd": r(budget[0]),
            "total_revised_usd": r(budget[1]),
            "total_actual_ytd_usd": r(budget[2]),
            "total_variance_usd": r(budget[3]),
            "variance_pct": r(budget[2] / budget[1] - 1) if budget[1] else None,
            "utilization_pct": r(budget[2] / budget[1]) if budget[1] else None,
            "over_budget_lines": int(budget[4]),
            "underspend_lines": int(budget[5]),
            "on_track_lines": int(budget[6]),
        },
        "capital": {
            "projects": int(capital[6]),
            "total_budget_usd": r(capital[0]),
            "total_spent_usd": r(capital[1]),
            "total_remaining_usd": r(capital[2]),
            "pct_spent": r(capital[1] / capital[0]) if capital[0] else None,
            "over_budget_projects": int(capital[3]),
            "at_risk_projects": int(capital[4]),
            "complete_projects": int(capital[5]),
        },
        "grants": {
            "grants": int(grants[4]),
            "total_award_usd": r(grants[0]),
            "total_drawn_usd": r(grants[1]),
            "total_remaining_usd": r(grants[2]),
            "utilization_pct": r(grants[1] / grants[0]) if grants[0] else None,
            "over_drawn_grants": int(grants[3]),
        },
        "vendors": {
            "vendors": int(vendors[5]),
            "purchase_orders": int(vendors[4]),
            "total_po_usd": r(vendors[0]),
            "total_paid_usd": r(vendors[1]),
            "total_remaining_usd": r(vendors[2]),
            "overpaid_pos": int(vendors[3]),
        },
        "funds": {
            "funds": int(funds[5]),
            "total_beginning_balance_usd": r(funds[0]),
            "total_revenue_usd": r(funds[1]),
            "total_expenditure_usd": r(funds[2]),
            "total_ending_balance_usd": r(funds[3]),
            "reconciled_funds": int(funds[4]),
        },
        "by_department": [
            {"department_code": d[0], "revised_budget_usd": r(d[1]),
             "actual_ytd_usd": r(d[2])}
            for d in dept
        ],
    }
    with open(os.path.join(root, "outputs", "dashboard_data.json"), "w") as f:
        json.dump(dashboard, f, indent=2)
    print("wrote outputs/dashboard_data.json")

    # Reconciliation report (needs the exported mart CSVs, written above).
    import sys
    sys.path.insert(0, os.path.join(root, "scripts"))
    from reconciliation import run_all_controls
    report = run_all_controls(root)
    with open(os.path.join(root, "outputs", "reconciliation_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(f"wrote outputs/reconciliation_report.json: "
          f"{report['controls_passed']}/{report['controls_total']} controls passed")


if __name__ == "__main__":
    main()
