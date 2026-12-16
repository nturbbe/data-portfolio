# Benchling-style Biotech SaaS Analytics — Side Project

**SIDE PROJECT — SYNTHETIC DATA. Not production experience, not work
experience, not real Benchling or Salesforce data, not affiliated with
Benchling.**

A Snowflake-modeled dbt + Airflow analytics project built to demonstrate
the skills in the Benchling **Data Engineer (AI & Data Engineering,
AIDE)** posting ([Ashby](https://jobs.ashbyhq.com/benchling/c97e5668-29ee-4810-b7cc-35331ac123f5),
San Francisco hybrid 3 days/week, published 2026-11-18):

> "Own core data pipelines end to end: build and operate the ELT
> pipeline that moves data from Benchling's product, Salesforce, and
> third-party systems into Snowflake, modeled with dbt, and built to
> production standards — testing, monitoring, schema versioning."
>
> "Own data governance and pipeline health: maintain Snowflake access
> controls (RBAC), monitor data quality, uphold PII-handling and
> data-access policy, and manage warehouse cost and performance."
>
> "Contribute to platform strategy: warehouse architecture, semantic
> layer/metrics store design."

Nice-to-haves this project covers: product behavioural data + modern
BI (Sigma/Looker/Tableau) in a self-service model, product/usage
analytics instrumentation and event-taxonomy governance, GTM analytics
(Salesforce-shaped), AI-usage telemetry / LLM observability with
curated data, a metrics layer, and a biotech/SaaS domain.

## What was built

Synthetic biotech-SaaS data (fixed seed 42, 90 days 2026-09-01–2026-11-29):

- 40 fictional accounts, 169 users, 200 opportunities, 6 quota rows
- 30,000 product events (14 taxonomy-governed event types)
- 2,000 AI agent runs (4 agents, 3 models, tokens/latency/eval/cost)

## Architecture

```mermaid
flowchart LR
    CSV["data/raw/*.csv\n(synthetic, seed 42)"] --> STG["dbt staging\n6 stg_* models"]
    STG --> INT["dbt intermediate\nint_product_usage_daily\nint_ai_usage_daily\nint_account_health"]
    INT --> MART["dbt marts (tables)\nmart_product_adoption_daily\nmart_gtm_pipeline\nmart_ai_telemetry_daily\nmart_experiment_throughput"]
    STG --> SEM["semantic layer\nmetrics.yml + metricflow_time_spine\nWAU / throughput / eval pass rate\ncost per run / pipeline coverage"]
    MART --> OUT["outputs/marts/*.csv\noutputs/dashboard_data.json"]
    OUT --> SITE["portfolio site\n(dashboard/self-service-bi-spec.md)"]
    DAG["Airflow DAG\nbenchling_daily_elt\nextract -> dbt -> test -> DQ -> export"]
    DAG -.-> MART
```

| Layer | Models |
| --- | --- |
| staging | `stg_accounts`, `stg_users`, `stg_opportunities`, `stg_sales_targets`, `stg_product_events`, `stg_ai_agent_runs` |
| intermediate | `int_product_usage_daily`, `int_ai_usage_daily`, `int_account_health` |
| marts | `mart_product_adoption_daily` (90 rows), `mart_gtm_pipeline` (127 rows), `mart_ai_telemetry_daily` (90 rows), `mart_experiment_throughput` (520 rows) |
| semantic layer | `metrics.yml` (10 metrics, 3 semantic models) + `metricflow_time_spine` (731 days) |
| orchestration | `dags/benchling_daily_elt.py` (daily 06:00 UTC; structure-tested, not executed — see below) |

## Results — measured from the 2026-11-30 run (synthetic data)

All numbers below come from `outputs/dashboard_data.json`, computed
from the dbt mart outputs of this run. They are synthetic-data
measurements, not real product results.

- **Adoption:** DAU 127–150 (mean 138.2) over 90 days; 30,000 events;
  WAU 169 every week — flat, because the generator activates every
  user weekly (see caveats; reported as measured, not as a real signal).
- **R&D throughput:** 4,169 experiments created / 3,067 completed
  (73.6% completion); 4,735 notebook entries, 5,413 registry events,
  2,111 sequences uploaded; weekly completed 195–262.
- **AI telemetry:** 2,000 runs, 6,697,135 tokens, $62.21 total,
  $0.0311/run, eval pass rate **89.4%**; mean latency ~7.6s (synthetic,
  generator-drawn). By agent: notebook-summarizer 95.7% pass (best),
  protocol-assistant 82.0% (worst — the one to investigate first).
- **GTM:** open pipeline **$94,308,000**, closed-won $15,618,000,
  closed-lost $11,830,000 (200 opportunities). Monthly coverage:
  Jul 0.67x, Aug 1.14x, Sep 0.83x, Oct 0.86x, Nov 0.27x (partial month).
- **Account health:** healthy 15 / watch 13 / at-risk 12 (of 40).

## How to run locally (DuckDB — no Snowflake account needed)

```bash
# 1. Create a venv and install dbt
python3 -m venv .venv
source .venv/bin/activate
pip install dbt-duckdb duckdb

# 2. Generate the synthetic data (deterministic, seed 42)
python3 scripts/generate_synthetic_data.py
# accounts: 40, users: 169, opportunities: 200, events: 30000, AI runs: 2000

# 3. Build + test the dbt project (run from the dbt/ directory — staging
#    views resolve ../data/raw/*.csv relative to the working directory)
cd dbt
env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY \
  ../.venv/bin/dbt build --profiles-dir .
env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY \
  ../.venv/bin/dbt test --profiles-dir .
# (The env -u ... is needed in this sandbox: DuckDB chokes on the proxy
# URL in http_proxy. It is a sandbox quirk, not a project bug.)

# 4. Export the mart outputs + dashboard JSON (from the repo root)
cd ..
.venv/bin/python3 scripts/export_marts.py
# outputs/marts/*.csv, outputs/dashboard_data.json

# 5. DAG structural tests (stdlib only; Airflow not required)
python3 -m unittest discover -s tests -v
```

## How it would run on Snowflake (target `prod`, not executed here)

1. Copy `dbt/profiles.yml.example` to `dbt/profiles.yml` and fill in
   `YOUR_SNOWFLAKE_ACCOUNT` / user. Auth with key-pair auth or SSO —
   do **not** commit a password or private key (see `.gitignore`).
   Install the adapter: `pip install dbt-snowflake`.
2. Load the raw tables into Snowflake (`RAW` schema) — in production
   via the Airflow DAG (`dags/benchling_daily_elt.py`): product export,
   Salesforce connector, Finance quota sheet, AI telemetry stream.
3. Run dbt against Snowflake:
   ```bash
   cd dbt
   dbt build --target prod --profiles-dir .
   dbt test --target prod --profiles-dir .
   ```
4. Staging models branch on `target.type` — Snowflake reads
   `{{ source('raw', ...) }}`, DuckDB reads the CSVs with
   `read_csv_auto`. Everything downstream is the same SQL on both
   engines (one exception: `metricflow_time_spine` uses
   `GENERATOR + SEQ4()` on Snowflake and `RANGE` on DuckDB).

## Verification status (2026-11-30 run)

- ✅ Synthetic data generator runs (40 / 169 / 200 / 30,000 / 2,000 rows).
- ✅ `dbt build`: **PASS=68 WARN=0 ERROR=0 TOTAL=68** (1 seed, 5 table
  models, 53 data tests, 9 view models). dbt-core 1.12.7, dbt-duckdb
  1.11.1, duckdb 2.0.1, target `dev` (DuckDB).
- ✅ `dbt test`: **PASS=53 WARN=0 ERROR=0 TOTAL=53**.
- ✅ Re-verified 2026-11-30 (09:29 UTC): full pipeline re-run from
  regenerated seed-42 data reproduced the identical results above
  (build 68/68, test 53/53, DAG tests 10/10, same mart row counts and
  headline metrics); no code changes needed.
- ✅ Export script runs: 5 mart CSVs + `outputs/dashboard_data.json`.
- ✅ DAG structural tests: **10/10 pass** (`python3 -m unittest
  discover -s tests`).
- ⚠️ **Airflow execution NOT verified:** Airflow is not installed
  here and the DAG was never run by a scheduler. The DAG file is
  validated by AST structural tests only. Do not claim an Airflow run.
- ⚠️ **Snowflake execution NOT verified:** no Snowflake account
  exists; the `prod` target has never run. The Snowflake SQL is
  written to be compatible, not proven against Snowflake.
- ⚠️ **BI dashboards are a spec only** (`dashboard/self-service-bi-spec.md`):
  no Sigma / Looker / Tableau workbook has been built yet.
- ⚠️ **DQ gate (`dq_check`) is a contract, not an execution:** the
  four checks are defined in the DAG file; they need a Snowflake hook
  to run.
- No credentials were created and no paid API was called. Anonymous dbt
  usage telemetry is disabled (`send_anonymous_usage_stats: false` in
  `dbt_project.yml`).

## Fixes applied during the 2026-11-30 build (for the record)

The first `dbt build` failed at parse time; each failure was fixed and
the build re-run until green:

1. **Missing time spine** — "The semantic layer requires a time spine
   model with granularity DAY or smaller": added
   `dbt/models/metrics/metricflow_time_spine.sql` (731 days,
   2026-01-01–2027-12-31; `GENERATOR + SEQ4()` on Snowflake,
   `RANGE` on DuckDB).
2. **Semantic manifest validation** — `ai_agent_runs` semantic model
   had dimensions but no primary entity: added a `run` primary entity
   (`run_id`).
3. **Generic-test deprecation** (11 → 0 occurrences) — `accepted_values`
   and `relationships` args now nested under `arguments:` in
   `_staging.yml` and `_marts.yml`.
4. **DuckDB `parquet` extension download failure** — the extension was
   listed in `profiles.yml` but nothing reads parquet; removed the
   `extensions:` block from both profile files.
5. **Wrong target branch** — staging models branched on
   `target.name == 'snowflake'`, which can never be true (targets are
   named `dev` / `prod`); changed to `target.type == 'snowflake'`.

## Caveats (read before quoting any number)

- **WAU is flat at 169** (see "Generator behaviour" in `data/README.md`).
- **GTM coverage is an approximation:** monthly quota = quarterly
  quota / 3; May–June 2026 have no quota mapping (coverage null);
  November is a partial month. Do not blend monthly ratios into a
  single coverage number.
- **AI latency/cost are generator-drawn**, not measurements of a real
  model. The `avg_latency_ms` in the JSON is the mean of daily means.
- **PII is synthetic** (`*.example.com`, `+1-415-555-*`); staging is
  the PII boundary and marts carry no contact fields — see
  `docs/governance.md`.

## Layout

```
benchling-biotech-analytics/
├── README.md                      (this file)
├── portfolio-blurb.md             (paste-ready copy for the portfolio site)
├── .gitignore
├── data/
│   ├── README.md                  (synthetic-data notes + generator caveats)
│   └── raw/*.csv                  (generated, seed 42)
├── scripts/
│   ├── generate_synthetic_data.py (stdlib only)
│   └── export_marts.py            (DuckDB -> outputs/marts/*.csv + dashboard_data.json)
├── dbt/
│   ├── dbt_project.yml            (telemetry off; model/schema config)
│   ├── profiles.yml               (DuckDB dev — no credentials)
│   ├── profiles.yml.example       (Snowflake prod — placeholders only)
│   ├── models/staging/            (6 stg_* + _sources.yml + _staging.yml)
│   ├── models/intermediate/       (3 int_*)
│   ├── models/marts/              (4 marts + _marts.yml)
│   ├── models/metrics/            (metrics.yml + metricflow_time_spine.sql)
│   ├── seeds/taxonomy_events.csv  (14 governed events)
│   ├── tests/                     (4 singular tests)
│   ├── macros/utils.sql           (cents_to_dollars, mask_email)
│   └── docs/overview.md
├── dags/benchling_daily_elt.py    (daily ELT DAG, prod shape)
├── tests/test_dag.py              (DAG structural tests, 10 tests, stdlib)
├── docs/
│   ├── event_taxonomy.md + taxonomy.yml
│   ├── governance.md              (RBAC, PII, DQ, Snowflake cost/perf)
│   └── run_logs/dbt-build-2026-11-30.md
├── dashboard/self-service-bi-spec.md
└── outputs/
    ├── marts/*.csv
    └── dashboard_data.json
```
