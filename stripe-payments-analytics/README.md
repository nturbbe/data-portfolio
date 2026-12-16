# Stripe-style Payments Analytics — Side Project

**SIDE PROJECT — SYNTHETIC DATA. Not production experience, not work
experience, not real Stripe data, not affiliated with Stripe.** All
merchants, customers, transactions, refunds and disputes are fictional,
generated deterministically from seed 42. Card values are fake tokens
(`tok_visa_…`) with Stripe's published *test-card* last-4 values only —
no real card numbers, no real PANs, no real merchant names.

Built to cover the payments/fintech domain gap in the **Stripe Data
Analyst (San Francisco)** posting: SQL/Python, pipelines, and business
reporting/dashboards (BS + 3 years). It demonstrates the full loop an
analyst owns at a payments company — ingest payment attempts, model
authorisation → capture → refund → dispute, reconcile revenue, flag
fraud risk, and report it in a dashboard.

## What was built

| Piece | File | What it does |
| --- | --- | --- |
| Synthetic generator (seed 42) | `scripts/generate_synthetic_data.py` | 25 fictional merchants, 2,000 customers, 12,344 payment attempts, 538 refunds, 166 disputes over 90 days (2026-09-01–2026-11-29). Includes a 12-customer fraud ring (velocity bursts), 92 injected exact duplicates, and large-ticket ($2,500+) attempts so every fraud rule fires on real rows. |
| dbt pipeline (DuckDB) | `dbt/` | Staging (5 `stg_*` views) → intermediate (`int_payment_outcomes`, `int_fraud_flags`) → 4 marts (tables). See Architecture below. |
| Fraud rules (Python) | `src/fraud_rules.py` | Velocity (>5 attempts / customer / 60 min), amount threshold (≥ $2,500), duplicate (same customer + merchant + amount within 10 min); risk score 0–3 and low/medium/high tier. Mirrored in SQL (`int_fraud_flags`) so flags are auditable in the warehouse. |
| Tests | `tests/test_fraud_rules.py` (pytest), dbt tests | 12 pytest tests; 31 dbt data tests incl. 2 singular tests (reconciliation nets to zero; auth/capture bounds). |
| Dashboard spec | `dashboard/bi-dashboard-spec.md` | Power BI / Tableau-style layout; every number is measured from the mart outputs of this run. |
| Mart exports | `outputs/marts/*.csv`, `outputs/dashboard_data.json` | Exported from DuckDB after `dbt build`. |

## Architecture

```
data/raw/*.csv (synthetic, seed 42)
  └─ dbt staging (views): stg_merchants, stg_customers, stg_payments,
     stg_refunds, stg_disputes
       ├─ int_payment_outcomes: one row per attempt + refund/dispute
       │   outcomes + net_revenue_cents (captured − refunded − lost CBs)
       ├─ int_fraud_flags: velocity / amount / duplicate flags + risk tier
       └─ marts (tables):
            mart_daily_payments_summary      (90 rows)
            mart_merchant_performance        (25 rows)
            mart_fraud_risk_daily            (90 rows)
            mart_revenue_reconciliation      (90 rows)
  └─ outputs/marts/*.csv + outputs/dashboard_data.json
```

## How to run

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/generate_synthetic_data.py   # regenerates data/raw (seed 42)
.venv/bin/python -m pytest tests/ -q                  # fraud-rule unit tests
cd dbt && ../.venv/bin/dbt build                      # models + tests
cd .. && .venv/bin/python scripts/export_marts.py     # CSVs + dashboard_data.json
```

Requires Python 3.12; no credentials, no accounts, no network beyond pip install.

## Results — measured from the 2026-11-30 run (synthetic data)

All numbers below come from `outputs/dashboard_data.json`, computed from
the dbt mart outputs of this run. They are synthetic-data measurements,
not real payments results.

- **Volume:** 12,344 attempts over 90 days (108–164/day); 11,217 approved;
  10,794 captured. **Authorisation rate 90.87%**, capture rate 96.23%
  (of approved), average approved ticket **$99.44**.
- **Revenue reconciliation:** authorised **$1,115,366.90** → captured
  **$1,069,074.29** (uncaptured authorisations $46,292.61, i.e. voids) →
  refunded $38,339.17 → lost chargebacks $6,023.63 → **net revenue
  $1,024,711.49** (net retention 95.85% of captured). Daily net revenue
  $5,922.92–$19,760.61. Monthly net: Sep $370,012.61, Oct $348,682.46,
  Nov $306,016.42 (29 days).
- **Refunds & disputes:** 538 payments refunded — **refund rate 4.98%**
  of captured; 166 disputes — **dispute rate 1.54%** of captured.
  Dispute outcomes: won 68 ($5,368.20), lost 68 ($6,023.63),
  under review 30 ($2,162.00). Top dispute reason: unrecognized (40).
  Top decline reason: suspected_fraud (274 of 1,127 declines).
- **Fraud / risk:** 252 attempts flagged by ≥1 rule (**2.04%**);
  velocity 82, amount-threshold 102, duplicate 92 (all 92 injected
  duplicates caught). Risk tiers: low 12,092 / medium 228 / **high 24
  (0.19%)**. Flagged captured dollars $280,894.47 — dominated by the
  amount rule ($270,971.49) vs velocity ($54,136.67) and duplicates
  ($7,538.52); high-risk rows are counted in two rules, so the
  per-rule dollars sum to more than the flagged total. The 12-customer
  fraud ring authorises at **75.64%** vs 91.26% for everyone else.
- **Merchants:** top by net revenue **Northwind Outfitters $126,952.85**
  (1,469 attempts); bottom Ironwood Bakery $7,318.06 (132 attempts).
  Best authorisation: Alder Garden Center 96.22%; worst: Violet Kitchen
  Co. 86.61%; highest dispute rate: Harborlight Studio 2.28%.
  By currency: USD 5,117 attempts (91.28% auth); EUR 2,087; CAD 1,098;
  GBP 1,062; AUD 1,018; JPY 996; MXN 966. By card brand: Discover 91.78%,
  Visa 91.15%, Amex 90.77%, Mastercard 89.78% auth.

## Verification status (what was actually run, 2026-11-30)

- `dbt build`: **PASS=42, WARN=0, ERROR=0** — 4 table marts, 7 view
  models, 31 data tests, including the singular reconciliation test
  (net = captured − refunded − lost chargebacks, every day) and the
  auth/capture-bounds test. One cosmetic dbt 1.12 deprecation warning
  about generic-test arguments (6 occurrences); no failures.
- `dbt test` (standalone): **PASS=31, WARN=0, ERROR=0**.
- `pytest tests/`: **12 passed, 0 failed** (one off-by-one in the
  velocity rule was caught by the tests during development and fixed
  before the final run).
- **Python vs SQL cross-check:** the Python rules and the SQL flags were
  compared on a random sample of 400 payments: **399/400 agree**. The
  one mismatch is a known edge case — two burst attempts share the exact
  same timestamp, and the SQL `RANGE` window counts same-timestamp
  peers while the sequential Python evaluator counts only strictly
  prior rows. Documented here, not hidden.
- The generator, dbt project and tests are deterministic (seed 42);
  re-running the commands above reproduces the same row counts and
  the same metrics.

## Caveats (read before quoting any number)

- **All data is synthetic.** Rates (e.g. 1.54% dispute rate) are
  generator parameters, not benchmarks — do not cite them as industry
  figures. Merchant sizes use lognormal weights, so the merchant
  ranking reflects the generator's weights, not real performance.
- Amounts are stored in minor units (`amount_cents`); JPY rows store
  the yen value directly (no minor unit), so magnitudes stay comparable.
  Multi-currency dollars in this project are **nominal sums, not FX
  converted** — a real pipeline would convert to USD first.
- Refunds/disputes are attributed to the *payment's* date, not the
  refund/dispute date, so daily revenue reconciles to the payment
  cohort. Dispute outcomes are generator-drawn (won/lost/under review).
- No Airflow DAG is executed here (unlike the Benchling project, which
  ships a structure-tested DAG): orchestration is the documented
  run order above. The dbt project is DuckDB-local; no Stripe account,
  no Snowflake/BigQuery target, no PII.
