# Finance Dashboard Spec — City of Aldervale, FY2026 (Power BI-style)

**Status:** build spec, not a built PBIX. No Power BI license was available in
this environment. Every number below is a measured value from
`outputs/dashboard_data.json` (computed from the dbt mart outputs of the
2026-11-30 run). **All data is synthetic** (seed 42, fictional city).

**Sources:** `mart_budget_vs_actual` (11 rows), `mart_capital_project_spend`
(12), `mart_grant_utilization` (10), `mart_vendor_payments` (10),
`mart_fund_balance` (6). Grain and filters are stated per visual. Refresh:
re-run `scripts/generate_synthetic_data.py` → `dbt build` →
`scripts/export_marts.py`; the spec values must be re-read from the new
`dashboard_data.json`, never carried forward by hand.

## Page 1 — Executive finance overview

KPI cards (top row):

| KPI | Value (measured) |
| --- | --- |
| Total revised budget | $80,235,235.42 |
| Total actual YTD | $74,433,808.18 |
| Total variance | −$5,801,427.24 (−7.3%) |
| Budget utilization | 92.8% |
| Over-budget lines | 2 of 11 |
| Underspend lines | 2 of 11 |
| Total fund ending balance | $53,775,376.17 |
| Reconciliation rate | 100% (6/6 controls passed) |

Visual 1 — Budget vs actual by department (clustered bar, $):

| Department | Revised budget | Actual YTD |
| --- | --- | --- |
| Water Services (WTR) | $25,055,684.20 | $23,237,749.83 |
| Wastewater Services (WW) | $20,882,534.23 | $19,961,700.24 |
| Power & Energy (PWR) | $16,892,367.30 | $15,201,185.29 |
| Public Works (PW) | $9,531,061.33 | $9,502,014.92 |
| Finance & Administration (FIN) | $5,034,072.62 | $4,316,335.62 |
| Parks & Recreation (PRK) | $2,839,515.74 | $2,214,822.28 |

Visual 2 — Variance flag donut (from `mart_budget_vs_actual.variance_flag`):
ON_TRACK 7, OVER_BUDGET 2, UNDERSPEND 2.

Visual 3 — Exceptions table (the page's action list; every row is a seeded,
control-verified exception):

| Type | ID | Detail | Amount |
| --- | --- | --- | --- |
| Over-budget line | BL-02 (Water / Capital Projects Fund) | actual $6,696,822.43 vs revised $6,317,757.01 | +$379,065.42 (+6.0%) |
| Over-budget line | BL-07 (Public Works / General Fund) | actual $6,282,824.18 vs revised $6,099,829.30 | +$182,994.88 (+3.0%) |
| Over-budget project | CP-011 SCADA System Upgrade | spent $3,224,000.00 vs budget $3,100,000.00 | +$124,000.00 (104%) |
| Over-drawn grant | G-010 Emergency Communications Upgrade Grant | drawn $988,000.00 vs award $950,000.00 | +$38,000.00 (104%) |
| Overpaid PO | PO-014 (Blue Ridge Paving LLC) | paid $414,050.93 vs PO $383,380.49 | +$30,670.44 (108%) |
| Overpaid PO | PO-037 (Metro Fleet Services) | paid $490,408.33 vs PO $426,442.03 | +$63,966.30 (115%) |

## Page 2 — Capital projects

KPI cards: 12 projects; total budget $40,000,000.00; spent $33,741,500.00
(84.4%); remaining $6,258,500.00; 1 OVER_BUDGET, 1 AT_RISK, 3 COMPLETE.

Visual — Project spend vs budget (bar + % spent), sorted by pct spent desc:

| Project | Budget | Spent | % spent | Flag |
| --- | --- | --- | --- | --- |
| CP-011 SCADA System Upgrade | $3,100,000.00 | $3,224,000.00 | 104% | OVER_BUDGET |
| CP-008 Community Center Roof Replacement | $850,000.00 | $850,000.00 | 100% | COMPLETE |
| CP-005 Substation Modernization Phase 2 | $4,800,000.00 | $4,752,000.00 | 99% | COMPLETE |
| CP-006 Solar Array at Water Treatment Plant | $2,400,000.00 | $2,328,000.00 | 97% | COMPLETE |
| CP-001 North Reservoir Pump Station Upgrade | $6,500,000.00 | $5,980,000.00 | 92% | AT_RISK |
| CP-003 Wastewater Plant Aeration Upgrade | $5,800,000.00 | $5,104,000.00 | 88% | ON_TRACK |
| CP-012 Bridge Street Sewer Rehabilitation | $2,600,000.00 | $2,158,000.00 | 83% | ON_TRACK |
| CP-002 Main Street Water Main Replacement | $4,200,000.00 | $3,276,000.00 | 78% | ON_TRACK |
| CP-010 Fleet Electrification Charging Hub | $2,750,000.00 | $1,952,500.00 | 71% | ON_TRACK |
| CP-004 Downtown Recycled Water Pipeline | $3,900,000.00 | $2,496,000.00 | 64% | ON_TRACK |
| CP-007 Storm Drain Rehabilitation — Elm District | $1,900,000.00 | $1,045,000.00 | 55% | ON_TRACK |
| CP-009 Park Irrigation Efficiency Project | $1,200,000.00 | $576,000.00 | 48% | ON_TRACK |

Slicer: department, fund. Flag definition: OVER_BUDGET = spent > budget;
AT_RISK = >90% spent and not complete; COMPLETE = project status complete.

## Page 3 — Grants

KPI cards: 10 grants; awards $19,020,000.00; drawn $14,946,600.00 (78.6%);
remaining $4,073,400.00; 1 OVER_DRAWN.

Visual — Grant utilization (bar, drawn vs award), sorted by utilization desc:

| Grant | Award | Drawn | Utilization | Flag |
| --- | --- | --- | --- | --- |
| G-010 Emergency Communications Upgrade Grant | $950,000.00 | $988,000.00 | 104% | OVER_DRAWN |
| G-007 Workforce Development Grant | $420,000.00 | $390,600.00 | 93% | HIGH_UTILIZATION |
| G-002 Infrastructure Resilience Grant | $3,200,000.00 | $2,912,000.00 | 91% | HIGH_UTILIZATION |
| G-001 Regional Water Quality Improvement Grant | $4,000,000.00 | $3,440,000.00 | 86% | ON_TRACK |
| G-009 Stormwater Capture Grant | $1,100,000.00 | $891,000.00 | 81% | ON_TRACK |
| G-006 Flood Mitigation Grant | $2,900,000.00 | $2,291,000.00 | 79% | ON_TRACK |
| G-003 Community Development Block Grant | $2,500,000.00 | $1,800,000.00 | 72% | ON_TRACK |
| G-004 Green Energy Transition Grant | $1,800,000.00 | $1,152,000.00 | 64% | ON_TRACK |
| G-005 Urban Forestry & Parks Grant | $650,000.00 | $377,000.00 | 58% | UNDERUTILIZED |
| G-008 Recycled Water Expansion Grant | $1,500,000.00 | $705,000.00 | 47% | UNDERUTILIZED |

Flag definition: OVER_DRAWN = drawn > award; HIGH_UTILIZATION = >90%;
UNDERUTILIZED = <60%.

## Page 4 — Vendor payments & fund balances

Vendor KPI cards: 10 vendors; 60 POs; committed $14,194,341.19; paid
$11,777,574.41; remaining $2,416,766.78; 2 overpaid POs ($94,636.74 total).

Visual — Vendor summary table (from `mart_vendor_payments`):

| Vendor | POs | Committed | Paid | Remaining | Flag |
| --- | --- | --- | --- | --- | --- |
| Aldervale Pipe & Supply Co. | 6 | $1,125,186.87 | $860,864.08 | $264,322.79 | PARTIALLY_PAID |
| Cascade Valve Works | 6 | $1,649,185.69 | $1,267,166.64 | $382,019.05 | PARTIALLY_PAID |
| Summit Electrical Contractors | 6 | $1,832,407.83 | $1,473,092.76 | $359,315.07 | PARTIALLY_PAID |
| Blue Ridge Paving LLC | 6 | $1,646,053.00 | $1,446,983.66 | $199,069.34 | OVERPAID (1 PO) |
| Harbor Chemical Supply | 6 | $1,350,217.24 | $1,350,217.24 | $0.00 | FULLY_PAID |
| Evergreen Landscaping Services | 6 | $1,211,118.83 | $925,495.25 | $285,623.58 | PARTIALLY_PAID |
| Metro Fleet Services | 6 | $1,484,017.10 | $1,220,270.56 | $263,746.54 | OVERPAID (1 PO) |
| Precision Instrumentation Inc. | 6 | $1,008,074.62 | $781,450.44 | $226,624.18 | PARTIALLY_PAID |
| Golden State Consulting Group | 6 | $1,830,386.67 | $1,394,340.44 | $436,046.23 | PARTIALLY_PAID |
| Pacific Office Solutions | 6 | $1,057,693.34 | $1,057,693.34 | $0.00 | FULLY_PAID |

Fund balance KPI cards: beginning $55,000,000.00; revenue $106,950,684.35;
expenditure $108,175,308.18; ending $53,775,376.17; 6/6 funds RECONCILED.

Visual — Fund roll-forward table (from `mart_fund_balance`):

| Fund | Beginning | Revenue | Expenditure | Ending | Net change |
| --- | --- | --- | --- | --- | --- |
| Capital Projects Fund | $15,000,000.00 | $34,100,238.86 | $37,889,154.29 | $11,211,084.57 | −$3,788,915.43 |
| General Fund | $8,200,000.00 | $12,350,253.91 | $12,108,092.07 | $8,442,161.84 | +$242,161.84 |
| Grants Fund | $2,100,000.00 | $1,555,890.01 | $1,555,890.01 | $2,100,000.00 | $0.00 |
| Power Enterprise Fund | $7,400,000.00 | $16,915,190.20 | $16,264,605.96 | $8,050,584.24 | +$650,584.24 |
| Water Enterprise Fund | $12,500,000.00 | $24,192,973.77 | $23,040,927.40 | $13,652,046.37 | +$1,152,046.37 |
| Wastewater Enterprise Fund | $9,800,000.00 | $17,836,137.60 | $17,316,638.45 | $10,319,499.15 | +$519,499.15 |

Note on totals: fund revenue ($106,950,684.35) and expenditure
($108,175,308.18) exceed the operating-budget totals because the fund
roll-forward includes capital spend ($33,741,500.00 across funds) and
fund-level revenues (including capital transfers into the Capital Projects
Fund). The operating budget-vs-actual total ($74,433,808.18) is operating
actuals only. Both tie out: C6 actuals tie-out difference is $0.00, and C2
fund-balance reconciliation passes 6/6.
