# Self-service BI spec (Sigma / Looker / Tableau)

One semantic layer, three audiences. Every chart below reads the
**same metric definitions** from `dbt/models/metrics/metrics.yml` —
no chart re-defines a metric in the BI tool. If a number disagrees
between two dashboards, the semantic layer is wrong, not the chart.

Tool note: this is a **spec**, not a built dashboard. No Sigma, Looker,
or Tableau workbook exists yet. The numbers in "Expected values" are
the measured values from the 2026-11-30 run
(`outputs/dashboard_data.json`) — use them to sanity-check a build,
not as a promise about any real product.

## Shared definitions (from the semantic layer)

| Metric | Definition | Grain | Do NOT |
| --- | --- | --- | --- |
| WAU | distinct users with ≥ 1 event in a 7-day window | week | sum DAU — double-counts users |
| Experiment throughput | experiments completed per period | day / week | divide by created in the same week without the completion-rate mart (lag exists) |
| AI eval pass rate | eval passes / total AI runs | day | average the daily rates — weight by runs |
| Cost per AI run | total AI cost / total AI runs | day | use list price — cost here is the generator's per-token price |
| GTM pipeline coverage | open pipeline / monthly quota (quarterly quota / 3) | account-month | blend monthly ratios into one number (quota is double-counted across rows) |

## Dashboard 1 — Product adoption (audience: Product)

Source: `mart_product_adoption_daily` + `mart_experiment_throughput`.

| Chart | Type | Metric / dimension | Expected values (2026-11-30 run) |
| --- | --- | --- | --- |
| DAU trend | line, daily | DAU | 127–150, mean 138.2 |
| WAU | KPI + weekly bar | WAU (count-distinct, 7-day) | 169 every week — see caveat |
| Experiments created vs completed | grouped bar, weekly | `mart_experiment_throughput` | 4,169 created / 3,067 completed, 73.6% completion |
| AI accept rate | KPI | accepted / (accepted + rejected) | 69.9% (1,490 / 2,131) |
| Throughput detail | table, account × week | created, completed, notebook entries, registry events, sequences | weekly completed 195–262 |

Caveat (show it on the dashboard, don't hide it): WAU is flat at 169
because the synthetic generator gives every user an event every week.
It proves the metric computes; it says nothing about real adoption.

## Dashboard 2 — GTM pipeline (audience: Sales, CS, Finance)

Source: `mart_gtm_pipeline`.

| Chart | Type | Metric / dimension | Expected values (2026-11-30 run) |
| --- | --- | --- | --- |
| Open pipeline | KPI | sum `open_pipeline_usd` | $94,308,000 |
| Closed-won / closed-lost | KPI | sums | $15,618,000 / $11,830,000 |
| Pipeline by month | bar, monthly | open pipeline, quota | Sep 0.83x, Oct 0.86x, Aug 1.14x, Jul 0.67x coverage |
| Pipeline by segment | bar | open pipeline by segment | Enterprise / Mid-Market / SMB |
| Account health | table | `int_account_health` health_band | healthy 15 / watch 13 / at-risk 12 (of 40 accounts) |

Caveats: coverage is a documented approximation (quarterly quota / 3);
May–June 2026 have no quota mapping (coverage null); November is a
partial month (window ends 2026-11-29). No PII on this dashboard —
the mart carries no contact name/email/phone (see `docs/governance.md`).

## Dashboard 3 — AI telemetry (audience: AI Platform / AIDE)

Source: `mart_ai_telemetry_daily`.

| Chart | Type | Metric / dimension | Expected values (2026-11-30 run) |
| --- | --- | --- | --- |
| Eval pass rate | KPI + daily line | eval passes / runs | 89.4% overall (2,000 runs) |
| Cost per run | KPI + daily line | total cost / runs | $0.0311 (total $62.21, 6,697,135 tokens) |
| Pass rate by agent | bar | per-agent eval pass rate | notebook-summarizer 95.7%, experiment-designer 89.2%, registry-curator 89.8%, protocol-assistant 82.0% |
| Latency | line, daily | avg / max latency_ms | mean of daily means 7,573.5 ms, max 24,895 ms |

Caveat: latency and cost are generator-drawn (synthetic per-token
prices, latency 400–25,000 ms by model) — they demonstrate the
telemetry pipeline, not any real model's performance. The lowest
pass-rate agent (protocol-assistant, 82.0%) is the one to investigate
first in a real deployment.

## Build order (when someone builds these for real)

1. Product adoption (marts are simplest, one grain: day).
2. AI telemetry (same grain, different audience).
3. GTM pipeline (needs the quota approximation understood first —
   Finance must sign off on quarterly-quota / 3 before anyone quotes
   a coverage number).
