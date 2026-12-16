# Stripe-style Payments Analytics — portfolio blurb

Built a synthetic payments analytics pipeline to learn the fintech
domain behind Stripe's Data Analyst role: 12,344 fictional payment
attempts across 25 merchants and 2,000 customers over 90 days, modelled
in dbt on DuckDB from staging through to four marts — daily payments,
merchant performance, fraud/risk, and revenue reconciliation. The
pipeline reconciles authorised ($1,115,367) to captured ($1,069,074)
to net revenue ($1,024,711) with a dbt test enforcing the identity
every day, and reports a 90.87% authorisation rate, 4.98% refund rate
and 1.54% dispute rate, all measured from the run, not assumed.

Added a fraud-rules module (velocity, $2,500 amount threshold and
duplicate-transaction detection) implemented in both Python and SQL,
covered by 12 passing pytest tests and cross-checked against the SQL
flags on a 400-payment sample (399/400 agreement, one documented
same-timestamp edge case). The rules flag 2.04% of attempts, including
all 92 injected duplicates and a 24-payment high-risk tier; a
12-customer synthetic fraud ring authorises at 75.64% versus 91.26%
for everyone else.

All data is synthetic (seed 42, fake tokenised cards, fictional
merchants) — a portfolio exercise in payments analytics, SQL/Python
pipelines and business reporting, not work experience. Verified:
`dbt build` 42/42, `dbt test` 31/31, pytest 12/12.
