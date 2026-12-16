"""Tests for the financial-controls / reconciliation module.

Runs against the real generated CSVs (data/raw) and exported marts
(outputs/marts) — so these tests require `dbt build` + `scripts/export_marts.py`
to have run first — plus unit tests on hand-built frames so the detector
logic is verified independently of the generator.
"""

import csv
import os
import sys

import pytest

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(ROOT, "scripts"))

from reconciliation import (  # noqa: E402
    check_budget_revision,
    check_capital_spend,
    check_fund_balance,
    check_grant_draws,
    check_po_payments,
    check_tie_out,
    run_all_controls,
)


def _read(rel):
    with open(os.path.join(ROOT, rel), newline="") as f:
        return list(csv.DictReader(f))


# --- integration: real generated data + real mart exports -------------------

def test_all_controls_pass_on_generated_data():
    report = run_all_controls(ROOT)
    assert report["controls_passed"] == report["controls_total"], report
    assert report["reconciliation_rate"] == 1.0


def test_budget_revision_reconciles_all_lines():
    result = check_budget_revision(_read("data/raw/budgets.csv"))
    assert result["status"] == "PASS"
    assert result["rows_checked"] == 11
    assert result["exceptions"] == []


def test_fund_balance_reconciles_all_funds():
    result = check_fund_balance(
        _read("data/raw/funds.csv"), _read("data/raw/revenues.csv"),
        _read("data/raw/actuals.csv"), _read("data/raw/capital_spend.csv"),
        _read("data/raw/capital_projects.csv"),
        _read("outputs/marts/mart_fund_balance.csv"),
    )
    assert result["status"] == "PASS"
    assert result["rows_checked"] == 6
    assert result["exceptions"] == []


def test_po_control_finds_exactly_the_seeded_overpayments():
    result = check_po_payments(
        _read("data/raw/purchase_orders.csv"),
        _read("data/raw/vendor_payments.csv"))
    assert result["status"] == "PASS"
    assert result["exceptions"] == ["PO-014", "PO-037"]
    assert result["rows_checked"] == 60


def test_grant_control_finds_exactly_the_seeded_overdraw():
    result = check_grant_draws(
        _read("data/raw/grants.csv"), _read("data/raw/grant_draws.csv"))
    assert result["status"] == "PASS"
    assert result["exceptions"] == ["G-010"]
    assert result["rows_checked"] == 10


def test_capital_control_finds_exactly_the_seeded_overspend():
    result = check_capital_spend(
        _read("data/raw/capital_projects.csv"),
        _read("data/raw/capital_spend.csv"))
    assert result["status"] == "PASS"
    assert result["exceptions"] == ["CP-011"]
    assert result["rows_checked"] == 12


def test_actuals_tie_out_to_mart():
    result = check_tie_out(
        _read("data/raw/actuals.csv"),
        _read("outputs/marts/mart_budget_vs_actual.csv"))
    assert result["status"] == "PASS"
    assert result["difference_usd"] == 0.0


def test_mart_variance_flags_match_seeded_design():
    rows = {r["budget_line_id"]: r for r in
            _read("outputs/marts/mart_budget_vs_actual.csv")}
    assert rows["BL-02"]["variance_flag"] == "OVER_BUDGET"
    assert rows["BL-07"]["variance_flag"] == "OVER_BUDGET"
    assert rows["BL-09"]["variance_flag"] == "UNDERSPEND"
    assert rows["BL-11"]["variance_flag"] == "UNDERSPEND"
    over = [k for k, r in rows.items() if r["variance_flag"] == "OVER_BUDGET"]
    assert over == ["BL-02", "BL-07"]


def test_mart_exception_flags_match_seeded_design():
    grants = {r["grant_id"]: r for r in
              _read("outputs/marts/mart_grant_utilization.csv")}
    assert grants["G-010"]["utilization_flag"] == "OVER_DRAWN"
    capital = {r["project_id"]: r for r in
               _read("outputs/marts/mart_capital_project_spend.csv")}
    assert capital["CP-011"]["spend_flag"] == "OVER_BUDGET"
    vendors = _read("outputs/marts/mart_vendor_payments.csv")
    assert sum(int(r["overpaid_po_count"]) for r in vendors) == 2
    funds = _read("outputs/marts/mart_fund_balance.csv")
    assert all(r["reconciliation_flag"] == "RECONCILED" for r in funds)


# --- unit: detector logic on hand-built frames ------------------------------

def test_po_detector_catches_an_unseeded_overpayment():
    pos = [{"po_id": "PO-X", "po_amount_usd": "100.00"}]
    pays = [{"po_id": "PO-X", "payment_amount_usd": "60.00"},
            {"po_id": "PO-X", "payment_amount_usd": "50.00"}]
    result = check_po_payments(pos, pays)
    assert result["status"] == "FAIL"  # detected set != seeded set
    assert result["exceptions"] == ["PO-X"]


def test_po_detector_passes_exact_payment():
    pos = [{"po_id": "PO-014", "po_amount_usd": "100.00"},
           {"po_id": "PO-037", "po_amount_usd": "200.00"}]
    pays = [{"po_id": "PO-014", "payment_amount_usd": "108.00"},
            {"po_id": "PO-037", "payment_amount_usd": "230.00"}]
    result = check_po_payments(pos, pays)
    assert result["status"] == "PASS"
    assert result["exceptions"] == ["PO-014", "PO-037"]


def test_budget_revision_detector_catches_a_bad_line():
    rows = [{"budget_line_id": "BL-Z", "adopted_budget_usd": "100.00",
             "adjustments_usd": "5.00", "revised_budget_usd": "999.00"}]
    result = check_budget_revision(rows)
    assert result["status"] == "FAIL"
    assert result["exceptions"] == ["BL-Z"]


def test_grant_detector_catches_overdraw_and_ignores_clean_grants():
    grants = [{"grant_id": "G-A", "award_amount_usd": "100.00"},
              {"grant_id": "G-010", "award_amount_usd": "100.00"}]
    draws = [{"grant_id": "G-A", "draw_amount_usd": "90.00"},
             {"grant_id": "G-010", "draw_amount_usd": "104.00"}]
    result = check_grant_draws(grants, draws)
    assert result["status"] == "PASS"
    assert result["exceptions"] == ["G-010"]


def test_capital_detector_tolerates_cents_but_not_dollars():
    projects = [{"project_id": "CP-011", "total_budget_usd": "100.00"},
                {"project_id": "CP-001", "total_budget_usd": "100.00"}]
    spend = [{"project_id": "CP-011", "spend_amount_usd": "104.00"},
             {"project_id": "CP-001", "spend_amount_usd": "100.005"}]
    result = check_capital_spend(projects, spend)
    assert result["status"] == "PASS"
    assert result["exceptions"] == ["CP-011"]
