# Data governance: RBAC, PII, data quality, cost & performance

How this project would run under the Benchling posting's governance
bar: "Maintain Snowflake access controls (RBAC), monitor data quality,
uphold PII-handling and data-access policy, and manage warehouse cost
and performance as usage grows." Everything below is the **design** for
the Snowflake (`prod`) target. Locally (DuckDB) none of it is enforced
by a warehouse — the PII masking is enforced in SQL, the rest is
documented as the operating model.

## RBAC (Snowflake roles)

| Role | Can read | Can write | Notes |
| --- | --- | --- | --- |
| `TRANSFORMER` | `RAW`, `ANALYTICS` | `ANALYTICS` (dbt models only) | dbt's role (`profiles.yml.example`, target `prod`). Key-pair auth, no passwords. |
| `ANALYST` | `ANALYTICS` (marts + semantic layer only) | — | No `RAW`, no staging. Analysts query marts and the metrics layer, never raw tables. |
| `SALES_OPS` | `ANALYTICS.MART_GTM_PIPELINE` | — | GTM mart only; no product-event or AI-telemetry detail. |
| `FINANCE` | `ANALYTICS.MART_GTM_PIPELINE` | `RAW.SALES_TARGETS` | Owns quota targets; reads pipeline, writes only its own targets table. |
| `AI_PLATFORM` | `ANALYTICS.MART_AI_TELEMETRY_DAILY` | `RAW.AI_AGENT_RUNS` | Owns the telemetry feed; no access to GTM amounts. |
| `SECURITY_ADMIN` | `SNOWFLAKE.ACCOUNT_USAGE` | roles/grants | Owns the role graph; reviews grants quarterly. |

Rules: no shared logins; no role grants to individual users (grant to a
role, grant the role to the user); `ANALYST` never gets `RAW` — if an
analyst needs a raw field, it goes through a mart with PII masked.

## PII handling

PII in this project (all synthetic — names/emails are invented):

| Field | Where it lives | Exposure rule |
| --- | --- | --- |
| `primary_contact_name`, `primary_contact_email`, `primary_contact_phone` | `stg_accounts` (staging only) | **Never in a mart.** `mart_gtm_pipeline` carries no contact fields at all. |
| `user_name`, `user_email` | `stg_users` (staging only) | **Never in a mart.** Marts carry `user_id` / `account_id` only. |
| `user_email` (if ever needed in a mart) | — | Use the `mask_email` macro (`dbt/macros/utils.sql`): `***@domain`. The macro is tested by inspection, not by a unit test — flag before relying on it in production. |

Staging is the PII boundary: anything downstream of staging must not
introduce a PII column without a masking step and a review. The
`dbt_project.yml` schema config puts staging in its own schema so the
`ANALYST` role can be denied the whole schema in one grant.

## Data-quality monitoring

Three layers, in the order they run (see `dags/benchling_daily_elt.py`):

1. **dbt tests** (53 in this repo, all passing 2026-11-30): `unique` /
   `not_null` on keys, `accepted_values` on segments/stages/agents,
   `relationships` on every foreign key, plus 4 singular tests
   (taxonomy validity, AI latency ≥ 0, AI cost sanity, events →
   known accounts).
2. **DAG `dq_check` gate** (contract in the DAG file, not executed
   locally): freshness (`max(event_date) = yesterday`), row counts,
   null eval-pass-rates, negative pipeline amounts. Runs **after**
   `dbt test`, **before** `export_marts` — a failing gate blocks the
   dashboard refresh.
3. **Ongoing monitoring** (production, not built here): dbt test
   failures alerted to the data on-call; mart row-count and freshness
   tracked daily; the taxonomy quarantine table reviewed weekly by the
   owning team (see `docs/event_taxonomy.md`).

Freshness SLA: marts refresh daily by 07:30 UTC (DAG 06:00 UTC + 90-min
SLA on dbt run/test). A missed SLA pages the on-call; a stale AI feed
(≤ 24h) warns instead of failing — see the DAG's
`AI_STALE_TOLERANCE_HOURS` note.

## Warehouse cost & performance (Snowflake)

- **Warehouse sizing:** one `TRANSFORMING_WH` (X-Small, auto-suspend
  60s) for dbt; BI queries run on a separate `BI_WH` so an analyst's
  ad-hoc query can never block the morning pipeline. Never share one
  warehouse between transforms and BI.
- **Cost controls:** resource monitors with a monthly credit budget and
  a 75% / 90% alert; `STATEMENT_TIMEOUT_IN_SECONDS` on the BI role;
  `MAX_CONCURRENCY_LEVEL` on `BI_WH` to cap runaway dashboards.
- **Performance:** marts are tables (not views) so BI reads don't
  re-run staging; cluster `MART_GTM_PIPELINE` on `PIPELINE_MONTH` and
  `MART_EXPERIMENT_THROUGHPUT` on `WEEK_START` once they exceed ~10M
  rows (at this synthetic scale — 520 rows — clustering is pointless,
  and the project does not pretend otherwise); partition pruning comes
  from filtering on the date column first in every BI query.
- **What this repo does NOT do:** no Snowflake account exists here, so
  no warehouse, cost, or query-profile numbers are claimed. The DuckDB
  run is a functional check of the SQL, not a performance benchmark.
