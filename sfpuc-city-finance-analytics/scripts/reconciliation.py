#!/usr/bin/env python3
"""Financial-controls / reconciliation module for the SFPUC side project.

SYNTHETIC DATA ONLY — checks run over the generated CSVs in data/raw and the
exported mart CSVs in outputs/marts. Pure stdlib; no warehouse needed.

Controls:
  C1 budget_revision   revised budget == adopted + adjustments (to the cent)
  C2 fund_balance      ending == beginning + revenue - expenditure (to the cent)
  C3 po_payments       payments per PO must not exceed the PO amount
  C4 grant_draws       draws per grant must not exceed the award
  C5 capital_spend     spend per project must not exceed the project budget
  C6 tie_out           sum of raw actuals == mart budget-vs-actual total

Controls C3–C5 are *exception detectors*: the generator seeds exactly one
known exception per control (PO-014 and PO-037 overpaid, G-010 over-drawn,
CP-011 over budget). A control passes when the detected exception set equals
the seeded set exactly — so the test proves the detector works, not that the
data is artificially clean.

Run:  python3 scripts/reconciliation.py
"""

import csv
import json
import os
from collections import defaultdict

TOLERANCE = 0.01

# Seeded exceptions the generator deliberately plants (see
# scripts/generate_synthetic_data.py). The controls must find exactly these.
EXPECTED_PO_OVERPAY = {"PO-014", "PO-037"}
EXPECTED_GRANT_OVERDRAW = {"G-010"}
EXPECTED_CAPITAL_OVERSPEND = {"CP-011"}


def _read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def _money(row, col):
    return float(row[col])


def check_budget_revision(budget_rows):
    """C1: revised == adopted + adjustments for every budget line."""
    failures = []
    for r in budget_rows:
        expected = _money(r, "adopted_budget_usd") + _money(r, "adjustments_usd")
        if abs(_money(r, "revised_budget_usd") - expected) >= TOLERANCE:
            failures.append(r["budget_line_id"])
    return {
        "control": "C1_budget_revision",
        "rows_checked": len(budget_rows),
        "exceptions": failures,
        "status": "PASS" if not failures else "FAIL",
    }


def check_fund_balance(fund_rows, revenue_rows, actual_rows, spend_rows,
                      project_rows, mart_rows):
    """C2: ending == beginning + revenue - (operating + capital) per fund.

    Verified two independent ways: (a) the mart's own columns satisfy the
    identity, and (b) the mart's ending balance matches an independent
    recomputation from the raw CSVs. Both must hold, to the cent.
    """
    revenue = defaultdict(float)
    for r in revenue_rows:
        revenue[r["fund_id"]] += _money(r, "revenue_amount_usd")
    operating = defaultdict(float)
    for r in actual_rows:
        operating[r["fund_id"]] += _money(r, "actual_amount_usd")
    project_fund = {r["project_id"]: r["fund_id"] for r in project_rows}
    capital = defaultdict(float)
    for r in spend_rows:
        capital[project_fund[r["project_id"]]] += _money(r, "spend_amount_usd")
    failures = []
    detail = {}
    for m in mart_rows:
        fid = m["fund_id"]
        expected = (
            _money(m, "beginning_balance_usd")
            + revenue[fid]
            - operating[fid]
            - capital[fid]
        )
        identity_ok = abs(
            _money(m, "ending_balance_usd")
            - (_money(m, "beginning_balance_usd")
               + _money(m, "total_revenue_usd")
               - _money(m, "total_expenditure_usd"))
        ) < TOLERANCE
        recompute_ok = abs(_money(m, "ending_balance_usd") - expected) < TOLERANCE
        detail[fid] = {
            "beginning": _money(m, "beginning_balance_usd"),
            "revenue": round(revenue[fid], 2),
            "expenditure": round(operating[fid] + capital[fid], 2),
            "ending": round(expected, 2),
        }
        if not (identity_ok and recompute_ok):
            failures.append(fid)
    return {
        "control": "C2_fund_balance",
        "rows_checked": len(mart_rows),
        "exceptions": failures,
        "status": "PASS" if not failures else "FAIL",
        "detail": detail,
    }


def check_po_payments(po_rows, payment_rows):
    """C3: payments per PO must not exceed the PO amount. Seeded exceptions:
    PO-014 (108%) and PO-037 (115%)."""
    paid = defaultdict(float)
    for r in payment_rows:
        paid[r["po_id"]] += _money(r, "payment_amount_usd")
    exceptions = []
    for r in po_rows:
        if paid[r["po_id"]] > _money(r, "po_amount_usd") + TOLERANCE:
            exceptions.append(r["po_id"])
    detected = set(exceptions)
    return {
        "control": "C3_po_payments",
        "rows_checked": len(po_rows),
        "exceptions": sorted(exceptions),
        "expected_exceptions": sorted(EXPECTED_PO_OVERPAY),
        "status": "PASS" if detected == EXPECTED_PO_OVERPAY else "FAIL",
    }


def check_grant_draws(grant_rows, draw_rows):
    """C4: draws per grant must not exceed the award. Seeded exception: G-010."""
    drawn = defaultdict(float)
    for r in draw_rows:
        drawn[r["grant_id"]] += _money(r, "draw_amount_usd")
    exceptions = []
    for r in grant_rows:
        if drawn[r["grant_id"]] > _money(r, "award_amount_usd") + TOLERANCE:
            exceptions.append(r["grant_id"])
    detected = set(exceptions)
    return {
        "control": "C4_grant_draws",
        "rows_checked": len(grant_rows),
        "exceptions": sorted(exceptions),
        "expected_exceptions": sorted(EXPECTED_GRANT_OVERDRAW),
        "status": "PASS" if detected == EXPECTED_GRANT_OVERDRAW else "FAIL",
    }


def check_capital_spend(project_rows, spend_rows):
    """C5: spend per project must not exceed the project budget.
    Seeded exception: CP-011."""
    spent = defaultdict(float)
    for r in spend_rows:
        spent[r["project_id"]] += _money(r, "spend_amount_usd")
    exceptions = []
    for r in project_rows:
        if spent[r["project_id"]] > _money(r, "total_budget_usd") + TOLERANCE:
            exceptions.append(r["project_id"])
    detected = set(exceptions)
    return {
        "control": "C5_capital_spend",
        "rows_checked": len(project_rows),
        "exceptions": sorted(exceptions),
        "expected_exceptions": sorted(EXPECTED_CAPITAL_OVERSPEND),
        "status": "PASS" if detected == EXPECTED_CAPITAL_OVERSPEND else "FAIL",
    }


def check_tie_out(actual_rows, mart_budget_rows):
    """C6: sum of raw actuals must equal the mart's total actual YTD."""
    raw_total = round(sum(_money(r, "actual_amount_usd") for r in actual_rows), 2)
    mart_total = round(
        sum(_money(r, "actual_ytd_usd") for r in mart_budget_rows), 2)
    return {
        "control": "C6_actuals_tie_out",
        "rows_checked": len(actual_rows),
        "raw_total_usd": raw_total,
        "mart_total_usd": mart_total,
        "difference_usd": round(mart_total - raw_total, 2),
        "exceptions": [],
        "status": "PASS" if abs(mart_total - raw_total) < TOLERANCE else "FAIL",
    }


def run_all_controls(root):
    """Run every control over data/raw and outputs/marts under `root`."""
    raw = os.path.join(root, "data", "raw")
    marts = os.path.join(root, "outputs", "marts")
    data = {
        "funds": _read_csv(os.path.join(raw, "funds.csv")),
        "budgets": _read_csv(os.path.join(raw, "budgets.csv")),
        "actuals": _read_csv(os.path.join(raw, "actuals.csv")),
        "revenues": _read_csv(os.path.join(raw, "revenues.csv")),
        "capital_projects": _read_csv(os.path.join(raw, "capital_projects.csv")),
        "capital_spend": _read_csv(os.path.join(raw, "capital_spend.csv")),
        "grants": _read_csv(os.path.join(raw, "grants.csv")),
        "grant_draws": _read_csv(os.path.join(raw, "grant_draws.csv")),
        "purchase_orders": _read_csv(os.path.join(raw, "purchase_orders.csv")),
        "vendor_payments": _read_csv(os.path.join(raw, "vendor_payments.csv")),
    }
    mart_fund = _read_csv(os.path.join(marts, "mart_fund_balance.csv"))
    mart_budget = _read_csv(os.path.join(marts, "mart_budget_vs_actual.csv"))
    results = [
        check_budget_revision(data["budgets"]),
        check_fund_balance(data["funds"], data["revenues"], data["actuals"],
                           data["capital_spend"], data["capital_projects"],
                           mart_fund),
        check_po_payments(data["purchase_orders"], data["vendor_payments"]),
        check_grant_draws(data["grants"], data["grant_draws"]),
        check_capital_spend(data["capital_projects"], data["capital_spend"]),
        check_tie_out(data["actuals"], mart_budget),
    ]
    passed = sum(1 for r in results if r["status"] == "PASS")
    return {
        "controls": results,
        "controls_passed": passed,
        "controls_total": len(results),
        "reconciliation_rate": round(passed / len(results), 4),
    }


if __name__ == "__main__":
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    report = run_all_controls(root)
    print(json.dumps(report, indent=2))
    print(f"controls passed: {report['controls_passed']}/{report['controls_total']}"
          f" (reconciliation rate {report['reconciliation_rate']:.1%})")
