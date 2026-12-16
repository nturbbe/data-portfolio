# Stripe-style Payments Analytics — BI Dashboard Spec

**Source of every number:** `outputs/dashboard_data.json` + the mart CSVs
in `outputs/marts/`, from the dbt run on 2026-11-30. Synthetic data only
(90 days, 2026-09-01–2026-11-29). No number in this spec is invented;
figures that need a different cut were re-queried from the same DuckDB
marts and are listed with their source query in the notes. Target tool:
Power BI or Tableau; grain is the payment attempt.

## Page 1 — Executive overview (daily)

**KPI cards (90-day totals):**

| KPI | Value |
| --- | --- |
| Payment attempts | 12,344 |
| Authorisation rate | 90.87% (11,217 approved) |
| Capture rate (of approved) | 96.23% (10,794 captured) |
| Authorised dollars | $1,115,366.90 |
| Captured dollars | $1,069,074.29 |
| Net revenue | $1,024,711.49 |
| Net retention (net / captured) | 95.85% |
| Average approved ticket | $99.44 |
| Refund rate | 4.98% (538 payments, $38,339.17) |
| Dispute rate | 1.54% (166 disputes, $6,023.63 lost) |

**Charts:**

1. *Net revenue by day* (line, `mart_daily_payments_summary`):
   daily net $5,922.92–$19,760.61; monthly totals Sep $370,012.61,
   Oct $348,682.46, Nov $306,016.42 (29 days). Add a 7-day moving
   average — the daily series is noisy (108–164 attempts/day).
2. *Funnel: attempted → authorised → captured → net* (funnel visual):
   $1,115,366.90 authorised → $1,069,074.29 captured → $1,024,711.49
   net. The $46,292.61 authorised-but-uncaptured slice is voids.
3. *Attempts by day, coloured by auth rate* (bar + line): auth rate
   is the early-warning signal; a day below ~88% warrants a look at
   the decline-reason split.

**Filters:** date range, currency, card brand, merchant category.

## Page 2 — Revenue reconciliation

**Table (daily, `mart_revenue_reconciliation`):** authorised, captured,
uncaptured-authorised, refunded, chargeback-lost, net, capture rate %,
net retention %. The reconciliation identity is enforced by a dbt test
(`reconciliation_nets_to_zero`, passing): net = captured − refunded −
lost chargebacks, every day.

**Waterfall (90-day totals):** authorised $1,115,366.90 → −$46,292.61
uncaptured → captured $1,069,074.29 → −$38,339.17 refunds → −$6,023.63
lost chargebacks → net $1,024,711.49.

**Callout:** refunds ($38,339.17) are ~6.4× lost chargebacks
($6,023.63) — refunds, not disputes, are the bigger net-revenue leak
in this synthetic data. Dispute outcomes: won 68 ($5,368.20 recovered),
lost 68, under review 30 ($2,162.00 still at risk).

## Page 3 — Merchant performance

**Table (`mart_merchant_performance`, 25 rows):** attempts, auth rate,
captured, refunded, net revenue, avg ticket, refund rate, dispute
rate, disputes lost, distinct customers. Sort default: net revenue desc.

| Merchant | Attempts | Auth rate | Net revenue | Dispute rate |
| --- | --- | --- | --- | --- |
| Northwind Outfitters | 1,469 | 87.27% | $126,952.85 | 1.61% |
| Dunmore Workshop | 834 | 94.12% | $86,031.19 | 1.85% |
| Copperline Supply Co. | 917 | 88.99% | $67,047.17 | 1.40% |
| Fernwood Market | 739 | 94.59% | $66,539.90 | 2.20% |
| Alder Garden Center | 608 | 96.22% | $64,750.08 | 1.06% |
| … | … | … | … | … |
| Ironwood Bakery (lowest) | 132 | 87.88% | $7,318.06 | 0.00% |

**Findings to annotate on the page:**

- Best authorisation: Alder Garden Center 96.22%; worst: Violet
  Kitchen Co. 86.61% — a 9.6-point spread worth investigating
  (category? card mix? ticket size?).
- Highest dispute rate: Harborlight Studio 2.28% — above the 1.54%
  portfolio average; the first merchant to review.
- Northwind Outfitters is the largest merchant by volume (1,469
  attempts) but only 87.27% auth — volume leadership with a
  below-average auth rate is the page's main story.

**Charts:** scatter — auth rate (x) vs dispute rate (y), bubble size =
net revenue; bar — net revenue by merchant, top 10.

## Page 4 — Fraud & risk

**KPI cards (90-day totals, `mart_fraud_risk_daily`):**

| KPI | Value |
| --- | --- |
| Attempts flagged (≥1 rule) | 252 (2.04% of attempts) |
| Velocity flags (>5 / 60 min) | 82 |
| Amount-threshold flags (≥ $2,500) | 102 |
| Duplicate flags | 92 (all 92 injected duplicates caught) |
| High-risk tier (2+ rules) | 24 (0.19%) |
| Risk tiers | low 12,092 / medium 228 / high 24 |
| Flagged captured dollars | $280,894.47 |

**Charts:**

1. *Flagged attempts by day, stacked by rule* — velocity and duplicate
   flags cluster on burst days; the amount rule is steadier.
2. *Flagged captured dollars by rule* — amount rule $270,971.49,
   velocity $54,136.67, duplicate $7,538.52. Note on the visual:
   per-rule dollars overlap (high-risk rows trigger two rules), so they
   sum to more than the $280,894.47 flagged total — do not stack them
   as if disjoint.
3. *Fraud-ring vs portfolio auth rate* — fraud-ring customers 75.64%
   (312 attempts) vs 91.26% for all other customers: the issuer
   declines are already biting on the ring, which is why the velocity
   rule matters for the residual.

**Rule definitions (show on the page footer):** velocity = >5 attempts
by one customer in 60 minutes; amount = single attempt ≥ $2,500;
duplicate = same customer + merchant + amount within 10 minutes.
Rules live in `src/fraud_rules.py` (12/12 pytest tests) and are mirrored
in SQL in `int_fraud_flags` (399/400 agreement on a 400-payment sample;
the one miss is a same-timestamp peer edge case, documented in README).

## Page 5 — Payment mix (appendix)

- **By currency:** USD 5,117 attempts, 91.28% auth, $444,141.16
  captured; EUR 2,087 (90.75%); CAD 1,098 (90.62%); GBP 1,062
  (89.17% — lowest); AUD 1,018 (90.37%); JPY 996 (90.56%);
  MXN 966 (91.93% — highest). Currency dollars are nominal sums,
  not FX-converted (see README caveats).
- **By card brand:** Discover 3,187 attempts, 91.78% auth; Visa 2,996,
  91.15%; Amex 3,011, 90.77%; Mastercard 3,150, 89.78% (lowest).
- **Decline reasons (1,127 declines):** suspected_fraud 274,
  incorrect_cvc 221, expired_card 218, insufficient_funds 208,
  do_not_honor 206.
- **Dispute reasons (166):** unrecognized 40, product_not_received 35,
  credit_not_processed 33, duplicate 30, fraudulent 28.
- **Refund reasons (538):** duplicate 153, requested_by_customer 138,
  product_not_received 127, fraudulent 120.

## Data & refresh notes

- Sources: `mart_daily_payments_summary`, `mart_merchant_performance`,
  `mart_fraud_risk_daily`, `mart_revenue_reconciliation` (DuckDB,
  rebuilt by `dbt build`). Grain: payment attempt; refunds/disputes
  attributed to the payment's date.
- Refresh: re-run the generator + `dbt build` + `scripts/export_marts.py`
  (seed 42 — deterministic; same inputs give the same dashboard).
- Do not use this dashboard's rates as industry benchmarks: every rate
  is a property of the synthetic generator.
