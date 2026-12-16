# SFPUC City Finance Analytics — Side Project

**SIDE PROJECT — SYNTHETIC DATA. Not production experience, not work
experience, not real SFPUC or City data, not affiliated with SFPUC or any
government agency.** All departments, funds, vendors, grantors, projects,
and dollar figures are invented by a deterministic generator (seed 42) for
the fictional City of Aldervale. This project demonstrates skills; it is not
evidence of having done this work for an employer.

Built to cover the gaps in the **SFPUC Technology Engineer — Senior
Financial Application Developer** posting (application deadline Dec 4, 2026):
senior financial-application scope and government finance data. Mia's parallel
is her DTSC (California state government) data-engineering experience — 20+
ETL pipelines, 10M+ records/day, Azure Data Factory / Python / SQL, Power BI
/ Tableau, data-quality frameworks — applied here to a financial-application
domain: fund accounting, budget-vs-actual reporting, capital-project spend
tracking, grant utilization, vendor payments, and reconciliation controls.

## What was built

Synthetic city-utility finance data, FY2026 (2025-07–2026-06), 6 departments
(Water, Wastewater, Power, Public Works, Parks & Recreation, Finance &
Administration) and 6 funds (General, Water/Wastewater/Power Enterprise,
Capital Projects, Grants):

| Raw file | Rows |
| --- | --- |
| funds / budgets / actuals / revenues | 6 / 11 / 132 / 72 |
| capital_projects / capital_spend | 12 / 108 |
| grants / grant_draws | 10 / 91 |
| purchase_orders / vendor_payments | 60 / 117 |

## Architecture

```mermaid
flowchart LR
    CSV["data/raw/*.csv\n(synthetic, seed 42)"] --> STG["dbt staging\n10 stg_* models"]
    STG --> INT["dbt intermediate\nint_budget_monthly\nint_fund_balance\nint_po_payments\nint_grant_utilization"]
    INT --> MART["dbt marts (tables)\nmart_budget_vs_actual\nmart_capital_project_spend\nmart_grant_utilization\nmart_vendor_payments\nmart_fund_balance"]
    MART --> OUT["outputs/marts/*.csv\noutputs/dashboard_data.json"]
    MART --> CTL["reconciliation controls\nscripts/reconciliation.py\n6 controls, pytest suite"]
    OUT --> DASH["dashboard/\nfinance-dashboard-spec.md"]
```

| Layer | Models |
| --- | --- |
| staging | `stg_funds`, `stg_budgets`, `stg_actuals`, `stg_revenues`, `stg_capital_projects`, `stg_capital_spend`, `stg_grants`, `stg_grant_draws`, `stg_purchase_orders`, `stg_vendor_payments` (10 views) |
| intermediate | `int_budget_monthly`, `int_fund_balance`, `int_po_payments`, `int_grant_utilization` (4 views) |
| marts | `mart_budget_vs_actual` (11 rows), `mart_capital_project_spend` (12), `mart_grant_utilization` (10), `mart_vendor_payments` (10), `mart_fund_balance` (6) |

## Results — measured from the 2026-11-30 run (synthetic data)

All numbers below come from `outputs/dashboard_data.json` and
`outputs/reconciliation_report.json`, computed from the dbt mart outputs of
this run. They are synthetic-data measurements, not real finance results.

- **dbt build: 77/77 passed** — 19 models (10 staging views, 4 intermediate
  views, 5 mart tables) + 58 data tests, 0 errors, 0 warnings. Standalone
  `dbt test`: **58/58 passed**.
- **pytest: 14/14 passed** (`tests/test_reconciliation.py`) — 9 integration
  tests on the real generated data and mart exports, 5 unit tests on
  hand-built frames.
- **Reconciliation controls: 6/6 passed (100% reconciliation rate).**
  C1 budget revision reconciles 11/11 lines (revised = adopted +
  adjustments, to the cent). C2 fund balance reconciles 6/6 funds
  (ending = beginning + revenue − expenditure, verified against an
  independent recomputation from the raw CSVs). C6 actuals tie-out:
  raw actuals $74,433,808.18 = mart total $74,433,808.18 (difference $0.00).
- **Budget vs actual:** adopted $79,400,000.00, revised $80,235,235.42,
  actual $74,433,808.18 — variance −$5,801,427.24 (−7.3%), utilization
  92.8%. Flags: **2 OVER_BUDGET** (BL-02 Water/Capital Projects +$379,065.42,
  +6.0%; BL-07 Public Works/General Fund +$182,994.88, +3.0%),
  **2 UNDERSPEND** (BL-09 Parks/General Fund −22.0%; BL-11 Finance/Grants
  Fund −18.0%), 7 ON_TRACK. Largest department: Water Services, revised
  $25,055,684.20, actual $23,237,749.83.
- **Capital projects:** 12 projects, $40,000,000 budget, $33,741,500 spent
  (84.4%), $6,258,500 remaining. **1 OVER_BUDGET** (CP-011 SCADA System
  Upgrade, 104% spent, −$124,000 remaining), 1 AT_RISK (CP-001 North
  Reservoir Pump Station Upgrade, 92%), 3 complete.
- **Grants:** 10 grants, $19,020,000 awarded, $14,946,600 drawn (78.6%),
  $4,073,400 remaining. **1 OVER_DRAWN** (G-010 Emergency Communications
  Upgrade Grant, 104%, −$38,000 remaining), 2 HIGH_UTILIZATION (G-002 91%,
  G-007 93%), 2 UNDERUTILIZED (G-005 58%, G-008 47%).
- **Vendor payments:** 10 vendors, 60 POs, $14,194,341.19 committed,
  $11,777,574.41 paid, $2,416,766.78 remaining. **2 overpaid POs**
  ($94,636.74 total: PO-014 Blue Ridge Paving LLC +$30,670.44, 108%;
  PO-037 Metro Fleet Services +$63,966.30, 115%), flagging 2 of 10 vendors
  OVERPAID; 2 vendors FULLY_PAID, 6 PARTIALLY_PAID.
- **Fund balances:** 6 funds, beginning $55,000,000.00, revenue
  $106,950,684.35, expenditure $108,175,308.18 (operating actuals +
  capital spend), ending $53,775,376.17 — **6/6 funds RECONCILED**.
  (Fund revenue/expenditure totals exceed the operating-budget totals
  because they include capital spend and fund-level revenues — see the
  dashboard spec.)

### Seeded exceptions — the controls are exception detectors, not clean-data theatre

The generator deliberately plants four exceptions (see `data/README.md`).
Every control that looks for exceptions passed by finding **exactly** the
seeded set — no more, no fewer: PO-014 + PO-037 overpaid, G-010 over-drawn,
CP-011 over budget. Unit tests additionally prove the detectors catch
unseeded overpayments and bad budget lines on hand-built frames.

## How to run locally (DuckDB — no warehouse account needed)

```bash
# 1. Create a venv and install dbt + pytest
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt   # dbt-duckdb 1.12.7, duckdb 2.0.1, pytest 9.2.0

# 2. Generate the synthetic data (deterministic, seed 42)
python3 scripts/generate_synthetic_data.py
# funds: 6, budgets: 11, actuals: 132, revenues: 72, capital_projects: 12,
# capital_spend: 108, grants: 10, grant_draws: 91, POs: 60, payments: 117

# 3. Build + test the dbt project (run from the dbt/ directory)
cd dbt
env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY \
  ../.venv/bin/dbt build --profiles-dir .
env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY \
  ../.venv/bin/dbt test --profiles-dir .
# (The env -u ... is needed in this sandbox: DuckDB chokes on the proxy
# URL in http_proxy. It is a sandbox quirk, not a project bug.)

# 4. Export the mart outputs + dashboard JSON + reconciliation report
cd ..
.venv/bin/python scripts/export_marts.py
# outputs/marts/*.csv, outputs/dashboard_data.json,
# outputs/reconciliation_report.json

# 5. Reconciliation controls (pytest; needs the exported marts from step 4)
.venv/bin/python -m pytest tests/ -v
# 14 passed

# Controls alone, without pytest:
.venv/bin/python scripts/reconciliation.py
```

## Gap coverage (SFPUC Senior Financial Application Developer)

| Posting gap | What covers it here |
| --- | --- |
| Senior financial-application scope | End-to-end finance pipeline: budgets, funds, capital, grants, payments — not a single-table demo |
| Government finance data | Fund accounting (6 funds, governmental + enterprise + capital + special revenue), budget adoption/adjustment/revision, grant accounting |
| Financial controls / reconciliation | 6 controls (C1–C6) + 3 singular dbt tests + 14 pytest tests; exception detectors proven against seeded exceptions |
| Variance / management reporting | Budget-vs-actual, capital-spend, and grant-utilization marts with OVER_BUDGET / UNDERSPEND / AT_RISK / OVER_DRAWN flags; Power BI-style dashboard spec with measured metrics |
| Data quality | 58 dbt tests (not_null, unique, relationships, accepted_values, singular reconciliation tests); tie-out raw actuals = mart total, $0.00 difference |
| dbt + SQL modeling | 19 dbt models, staging → intermediate → marts, DuckDB locally |

## Caveats

- All data is synthetic and constructed to mostly reconcile; the four seeded
  exceptions are the only breaks, by design. Real finance data has messier
  failure modes (late postings, reclasses, interfund transfers) that this
  project does not model.
- FY2026 is a full 12-month year, so "YTD" here is the full-year total.
- The dashboard spec (`dashboard/finance-dashboard-spec.md`) is a build
  spec with measured values, not a built Power BI file — no Power BI license
  was available in this environment.
- Variance flags use fixed thresholds (over budget = actual > revised;
  underspend = actual < 85% of revised; capital at-risk = >90% spent and not
  complete; grant high utilization = >90%). They are documented in the mart
  models, not tuned to any real policy.
