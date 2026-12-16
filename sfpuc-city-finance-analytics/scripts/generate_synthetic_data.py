#!/usr/bin/env python3
"""Generate synthetic city-finance data for the SFPUC side project.

SYNTHETIC DATA ONLY. Every department, fund, vendor, grantor, project and
dollar figure is invented by this generator (fixed seed 42). Nothing here is
real government data, a real vendor, or a real person. The fictional city is
"Aldervale" — it does not exist.

Fiscal year: FY2026 = 2025-07 .. 2026-06 (12 months).

Deterministic: re-running with the same seed reproduces byte-identical CSVs
(modulo file ordering, which is fixed by construction).

Seeded exceptions (deliberate, for the reconciliation controls to catch):
  * PO-014  — vendor payments total 108% of the purchase order amount.
  * PO-037  — vendor payments total 115% of the purchase order amount.
  * G-010   — grant draws total 104% of the award.
  * CP-011  — capital spend totals 104% of the project budget.
Everything else is constructed to reconcile exactly.
"""

import csv
import os
import random

SEED = 42
FY_MONTHS = [
    "2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12",
    "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06",
]

DEPARTMENTS = [
    ("WTR", "Water Services"),
    ("WW", "Wastewater Services"),
    ("PWR", "Power & Energy"),
    ("PW", "Public Works"),
    ("PRK", "Parks & Recreation"),
    ("FIN", "Finance & Administration"),
]

FUNDS = [
    ("GF", "General Fund", "governmental"),
    ("WEF", "Water Enterprise Fund", "enterprise"),
    ("WWF", "Wastewater Enterprise Fund", "enterprise"),
    ("PEF", "Power Enterprise Fund", "enterprise"),
    ("CPF", "Capital Projects Fund", "capital"),
    ("GRF", "Grants Fund", "special_revenue"),
]

# budget_line_id, dept, fund, adopted_budget, target_utilization
# (target_utilization = actual_ytd / revised_budget; two lines over budget,
#  two lines underspent, the rest 0.88-0.99 — drawn with the seeded RNG.)
BUDGET_LINES = [
    ("BL-01", "WTR", "WEF", 18_400_000, None),
    ("BL-02", "WTR", "CPF", 6_200_000, 1.06),   # seeded OVER_BUDGET
    ("BL-03", "WW", "WWF", 15_800_000, None),
    ("BL-04", "WW", "CPF", 5_400_000, None),
    ("BL-05", "PWR", "PEF", 12_600_000, None),
    ("BL-06", "PWR", "CPF", 4_100_000, None),
    ("BL-07", "PW", "GF", 5_900_000, 1.03),     # seeded OVER_BUDGET
    ("BL-08", "PW", "CPF", 3_300_000, None),
    ("BL-09", "PRK", "GF", 2_750_000, 0.78),    # seeded UNDERSPEND
    ("BL-10", "FIN", "GF", 3_100_000, None),
    ("BL-11", "FIN", "GRF", 1_850_000, 0.82),   # seeded UNDERSPEND
]

FUND_BEGINNING = {
    "GF": 8_200_000, "WEF": 12_500_000, "WWF": 9_800_000,
    "PEF": 7_400_000, "CPF": 15_000_000, "GRF": 2_100_000,
}
# Revenue coverage of each fund's annual expenditure (CPF draws down balance).
FUND_REVENUE_COVERAGE = {
    "GF": 1.02, "WEF": 1.05, "WWF": 1.03, "PEF": 1.04, "CPF": 0.90, "GRF": 1.00,
}

# project_id, name, dept, fund, budget, start_month, end_month, status, spend_pct
CAPITAL_PROJECTS = [
    ("CP-001", "North Reservoir Pump Station Upgrade", "WTR", "CPF", 6_500_000, "2025-07", "2026-03", "in_progress", 0.92),
    ("CP-002", "Main Street Water Main Replacement", "WTR", "WEF", 4_200_000, "2025-08", "2026-06", "in_progress", 0.78),
    ("CP-003", "Wastewater Plant Aeration Upgrade", "WW", "CPF", 5_800_000, "2025-07", "2026-05", "in_progress", 0.88),
    ("CP-004", "Downtown Recycled Water Pipeline", "WTR", "CPF", 3_900_000, "2025-10", "2026-06", "in_progress", 0.64),
    ("CP-005", "Substation Modernization Phase 2", "PWR", "PEF", 4_800_000, "2025-07", "2026-04", "complete", 0.99),
    ("CP-006", "Solar Array at Water Treatment Plant", "PWR", "CPF", 2_400_000, "2025-09", "2026-02", "complete", 0.97),
    ("CP-007", "Storm Drain Rehabilitation - Elm District", "PW", "CPF", 1_900_000, "2025-11", "2026-06", "in_progress", 0.55),
    ("CP-008", "Community Center Roof Replacement", "PRK", "GF", 850_000, "2025-07", "2025-12", "complete", 1.00),
    ("CP-009", "Park Irrigation Efficiency Project", "PRK", "CPF", 1_200_000, "2026-01", "2026-06", "in_progress", 0.48),
    ("CP-010", "Fleet Electrification Charging Hub", "PW", "CPF", 2_750_000, "2025-08", "2026-06", "in_progress", 0.71),
    ("CP-011", "SCADA System Upgrade", "WTR", "WEF", 3_100_000, "2025-07", "2026-06", "in_progress", 1.04),  # seeded OVER_BUDGET
    ("CP-012", "Bridge Street Sewer Rehabilitation", "WW", "WWF", 2_600_000, "2025-10", "2026-06", "in_progress", 0.83),
]

# grant_id, name, grantor (fictional), fund, award, utilization
GRANTS = [
    ("G-001", "Regional Water Quality Improvement Grant", "State Water Quality Trust (fictional)", "GRF", 4_000_000, 0.86),
    ("G-002", "Infrastructure Resilience Grant", "State Infrastructure Resilience Office (fictional)", "GRF", 3_200_000, 0.91),
    ("G-003", "Community Development Block Grant", "Federal Community Development Agency (fictional)", "GRF", 2_500_000, 0.72),
    ("G-004", "Green Energy Transition Grant", "State Clean Energy Fund (fictional)", "GRF", 1_800_000, 0.64),
    ("G-005", "Urban Forestry & Parks Grant", "Aldervale Community Foundation (fictional)", "GRF", 650_000, 0.58),
    ("G-006", "Flood Mitigation Grant", "State Flood Control Board (fictional)", "GRF", 2_900_000, 0.79),
    ("G-007", "Workforce Development Grant", "Regional Workforce Partnership (fictional)", "GRF", 420_000, 0.93),
    ("G-008", "Recycled Water Expansion Grant", "State Water Recycling Program (fictional)", "GRF", 1_500_000, 0.47),
    ("G-009", "Stormwater Capture Grant", "State Stormwater Program (fictional)", "GRF", 1_100_000, 0.81),
    ("G-010", "Emergency Communications Upgrade Grant", "State Emergency Services Fund (fictional)", "GRF", 950_000, 1.04),  # seeded OVER_DRAWN
]

VENDORS = [
    ("V-01", "Aldervale Pipe & Supply Co."),
    ("V-02", "Cascade Valve Works"),
    ("V-03", "Summit Electrical Contractors"),
    ("V-04", "Blue Ridge Paving LLC"),
    ("V-05", "Harbor Chemical Supply"),
    ("V-06", "Evergreen Landscaping Services"),
    ("V-07", "Metro Fleet Services"),
    ("V-08", "Precision Instrumentation Inc."),
    ("V-09", "Golden State Consulting Group"),
    ("V-10", "Pacific Office Solutions"),
]

# Seeded PO overpayments: po_id -> payments / po_amount.
PO_OVERPAY = {"PO-014": 1.08, "PO-037": 1.15}


def money(x):
    return round(float(x), 2)


def split_across_months(rng, total, months):
    """Split `total` across `months` with seeded random weights; the parts sum
    to exactly `total` (last month takes the rounding remainder)."""
    weights = [rng.uniform(0.7, 1.3) for _ in months]
    wsum = sum(weights)
    parts = [money(total * w / wsum) for w in weights]
    parts[-1] = money(total - sum(parts[:-1]))
    return parts


def write_csv(path, fieldnames, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def main():
    rng = random.Random(SEED)
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, "..", "data", "raw")

    # --- funds -------------------------------------------------------------
    write_csv(os.path.join(out, "funds.csv"),
              ["fund_id", "fund_name", "fund_type", "beginning_balance_usd"],
              [{"fund_id": fid, "fund_name": name, "fund_type": ftype,
                "beginning_balance_usd": f"{FUND_BEGINNING[fid]:.2f}"}
               for fid, name, ftype in FUNDS])

    # --- budgets -----------------------------------------------------------
    budget_rows, actual_rows = [], []
    line_revised = {}
    for line_id, dept, fund, adopted, target in BUDGET_LINES:
        adjustment = money(adopted * rng.uniform(-0.02, 0.04))
        revised = money(adopted + adjustment)
        line_revised[line_id] = revised
        if target is None:
            target = rng.uniform(0.88, 0.99)
        annual_actual = money(revised * target)
        budget_rows.append({
            "budget_line_id": line_id, "department_code": dept, "fund_id": fund,
            "fiscal_year": "FY2026", "adopted_budget_usd": f"{adopted:.2f}",
            "adjustments_usd": f"{adjustment:.2f}",
            "revised_budget_usd": f"{revised:.2f}",
        })
        monthly = split_across_months(rng, annual_actual, FY_MONTHS)
        for month, amt in zip(FY_MONTHS, monthly):
            actual_rows.append({
                "budget_line_id": line_id, "department_code": dept,
                "fund_id": fund, "fiscal_year": "FY2026",
                "actual_month": month, "actual_amount_usd": f"{amt:.2f}",
            })
    write_csv(os.path.join(out, "budgets.csv"),
              ["budget_line_id", "department_code", "fund_id", "fiscal_year",
               "adopted_budget_usd", "adjustments_usd", "revised_budget_usd"],
              budget_rows)
    write_csv(os.path.join(out, "actuals.csv"),
              ["budget_line_id", "department_code", "fund_id", "fiscal_year",
               "actual_month", "actual_amount_usd"],
              actual_rows)

    # --- capital projects + spend ------------------------------------------
    project_rows, spend_rows = [], []
    capital_by_fund = {fid: 0.0 for fid, _, _ in FUNDS}
    for pid, name, dept, fund, budget, start, end, status, pct in CAPITAL_PROJECTS:
        total_spend = money(budget * pct)
        project_rows.append({
            "project_id": pid, "project_name": name, "department_code": dept,
            "fund_id": fund, "total_budget_usd": f"{budget:.2f}",
            "start_month": start, "end_month": end, "status": status,
        })
        months = [m for m in FY_MONTHS if start <= m <= end]
        monthly = split_across_months(rng, total_spend, months)
        for month, amt in zip(months, monthly):
            spend_rows.append({
                "project_id": pid, "spend_month": month,
                "spend_amount_usd": f"{amt:.2f}",
            })
        capital_by_fund[fund] = money(capital_by_fund[fund] + total_spend)
    write_csv(os.path.join(out, "capital_projects.csv"),
              ["project_id", "project_name", "department_code", "fund_id",
               "total_budget_usd", "start_month", "end_month", "status"],
              project_rows)
    write_csv(os.path.join(out, "capital_spend.csv"),
              ["project_id", "spend_month", "spend_amount_usd"], spend_rows)

    # --- grants + draws ------------------------------------------------------
    grant_rows, draw_rows = [], []
    for gid, name, grantor, fund, award, util in GRANTS:
        total_drawn = money(award * util)
        grant_rows.append({
            "grant_id": gid, "grant_name": name, "grantor": grantor,
            "fund_id": fund, "award_amount_usd": f"{award:.2f}",
            "start_month": "2025-07", "end_month": "2026-06", "status": "active",
        })
        n_months = rng.randint(6, 12)
        months = rng.sample(FY_MONTHS, n_months)
        months.sort()
        monthly = split_across_months(rng, total_drawn, months)
        for month, amt in zip(months, monthly):
            draw_rows.append({
                "grant_id": gid, "draw_month": month,
                "draw_amount_usd": f"{amt:.2f}",
            })
    write_csv(os.path.join(out, "grants.csv"),
              ["grant_id", "grant_name", "grantor", "fund_id",
               "award_amount_usd", "start_month", "end_month", "status"],
              grant_rows)
    write_csv(os.path.join(out, "grant_draws.csv"),
              ["grant_id", "draw_month", "draw_amount_usd"], draw_rows)

    # --- purchase orders + vendor payments ----------------------------------
    dept_fund_lines = [(dept, fund) for _, dept, fund, _, _ in BUDGET_LINES]
    po_rows, pay_rows = [], []
    pay_seq = 0
    for i in range(1, 61):
        po_id = f"PO-{i:03d}"
        vendor_id, vendor_name = VENDORS[(i - 1) % len(VENDORS)]
        dept, fund = dept_fund_lines[(i - 1) % len(dept_fund_lines)]
        po_amount = money(rng.uniform(5_000, 450_000))
        po_rows.append({
            "po_id": po_id, "vendor_id": vendor_id, "vendor_name": vendor_name,
            "department_code": dept, "fund_id": fund,
            "po_amount_usd": f"{po_amount:.2f}",
            "po_date": rng.choice(FY_MONTHS[:6]) + "-15",
            "status": "open" if i % 4 else "closed",
        })
        ratio = PO_OVERPAY.get(po_id)
        if ratio is None:
            ratio = 1.00 if i % 5 == 0 else rng.uniform(0.55, 0.98)
        total_paid = money(po_amount * ratio)
        n_pay = rng.randint(1, 3)
        pay_months = sorted(rng.sample(FY_MONTHS, n_pay))
        parts = split_across_months(rng, total_paid, pay_months)
        for month, amt in zip(pay_months, parts):
            pay_seq += 1
            pay_rows.append({
                "payment_id": f"PAY-{pay_seq:04d}", "po_id": po_id,
                "vendor_id": vendor_id,
                "payment_date": month + "-" + f"{rng.randint(1, 28):02d}",
                "payment_amount_usd": f"{amt:.2f}",
                "payment_method": rng.choice(["ACH", "ACH", "check", "wire"]),
            })
    write_csv(os.path.join(out, "purchase_orders.csv"),
              ["po_id", "vendor_id", "vendor_name", "department_code", "fund_id",
               "po_amount_usd", "po_date", "status"],
              po_rows)
    write_csv(os.path.join(out, "vendor_payments.csv"),
              ["payment_id", "po_id", "vendor_id", "payment_date",
               "payment_amount_usd", "payment_method"],
              pay_rows)

    # --- revenues (derived AFTER actuals + capital spend, so fund balances
    #     reconcile by construction): revenue = coverage x fund expenditure.
    actual_by_fund = {fid: 0.0 for fid, _, _ in FUNDS}
    for r in actual_rows:
        actual_by_fund[r["fund_id"]] = money(
            actual_by_fund[r["fund_id"]] + float(r["actual_amount_usd"]))
    expend_by_fund = {fid: money(actual_by_fund[fid] + capital_by_fund[fid])
                      for fid in actual_by_fund}
    revenue_rows = []
    for fid, _, _ in FUNDS:
        annual = money(expend_by_fund[fid] * FUND_REVENUE_COVERAGE[fid])
        monthly = split_across_months(rng, annual, FY_MONTHS)
        for month, amt in zip(FY_MONTHS, monthly):
            revenue_rows.append({
                "fund_id": fid, "revenue_month": month,
                "revenue_amount_usd": f"{amt:.2f}",
                "revenue_source": "taxes_and_charges" if fid in ("GF", "WEF", "WWF", "PEF")
                else ("capital_transfers" if fid == "CPF" else "grant_revenue"),
            })
    write_csv(os.path.join(out, "revenues.csv"),
              ["fund_id", "revenue_month", "revenue_amount_usd", "revenue_source"],
              revenue_rows)

    counts = {
        "funds": len(FUNDS), "budgets": len(budget_rows),
        "actuals": len(actual_rows), "revenues": len(revenue_rows),
        "capital_projects": len(project_rows), "capital_spend": len(spend_rows),
        "grants": len(grant_rows), "grant_draws": len(draw_rows),
        "purchase_orders": len(po_rows), "vendor_payments": len(pay_rows),
    }
    print("generated (seed 42): " + ", ".join(f"{k}={v}" for k, v in counts.items()))
    print(f"total adopted budget: ${sum(b[3] for b in BUDGET_LINES):,.2f}")
    print(f"total revised budget: ${sum(line_revised.values()):,.2f}")
    print(f"total actuals: ${sum(float(r['actual_amount_usd']) for r in actual_rows):,.2f}")
    print(f"total capital budget: ${sum(p[4] for p in CAPITAL_PROJECTS):,.2f}")
    print(f"total grant awards: ${sum(g[4] for g in GRANTS):,.2f}")


if __name__ == "__main__":
    main()
