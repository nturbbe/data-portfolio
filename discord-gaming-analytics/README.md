# Discord Gaming Analytics — Side Project

**SIDE PROJECT — SYNTHETIC DATA. Not production experience, not work
experience, not real Discord data.**

A dbt + BigQuery (DuckDB locally) analytics project built to demonstrate
the skills in the Discord **Data Engineer, Gaming squad** posting
([job 8942144002](https://job-boards.greenhouse.io/discord/jobs/8942144002),
$160,000–$200,000):

> "Build and maintain well-modeled, tested, and documented datasets in
> BigQuery using dbt, with guidance from senior data engineers"
>
> "Write accurate, efficient SQL and Python to transform structured and
> unstructured data into curated datasets for analytics, experimentation,
> and ML"
>
> "Improve the reliability, freshness, and quality of existing datasets
> by adding tests, monitoring, and documentation"
>
> Squad focus — **Gaming**: "foundational gaming datasets, including
> third-party game data and user-to-game signals"

Bonus points this project covers:

- Experience with dbt, BigQuery, or similar modern analytics tools
- Experience building dashboards or reports in a BI tool such as
  Looker or Tableau (specs in `dashboard/`, portfolio site renders
  `outputs/dashboard_data.json`)
- Experience designing data models that support experimentation or
  product analytics (`mart_experiment_results`)
- Exposure to a semantic layer, metrics store, or shared metric
  definitions (`dbt/models/metrics/metrics.yml`)
- Experience with data quality testing, monitoring, or documentation
  practices (dbt tests, custom tests in `dbt/tests/`, docs)

## What was built

Synthetic gaming data (fixed seed 42, 90 days 2026-09-01–2026-11-29):

- 5,000 users, 20 fictional games, **60,000 sessions**
- Messages sent and voice minutes per session
- A/B experiment `game_recommendation_shelf_v1` (assigned 2026-10-15):
  treatment 2,559 / control 2,441 users. Conversion = played the
  recommended game at least once in the 14 days after assignment.
  The lift is **generated** into the sessions by the generator and then
  **measured** by the dbt mart — it is not a real product result.

## Architecture

```mermaid
flowchart LR
    CSV["data/raw/*.csv\n(synthetic, seed 42)"] --> STG["dbt staging\nstg_users / stg_games\nstg_sessions / stg_experiment_assignments"]
    STG --> INT["dbt intermediate\nint_user_daily\nint_user_game_daily"]
    INT --> MART["dbt marts (tables)\nmart_gaming_engagement_daily\nmart_game_performance\nmart_experiment_results\nmart_user_retention_cohorts"]
    STG --> SEM["semantic layer\nmetrics.yml\nDAU / WAU / avg session"]
    MART --> OUT["outputs/marts/*.csv\noutputs/dashboard_data.json"]
    OUT --> SITE["portfolio site\n(Looker / Tableau specs\nin dashboard/)"]
```

| Layer | Models |
| --- | --- |
| staging | `stg_users`, `stg_games`, `stg_sessions`, `stg_experiment_assignments` |
| intermediate | `int_user_daily`, `int_user_game_daily` |
| marts | `mart_gaming_engagement_daily`, `mart_game_performance`, `mart_experiment_results`, `mart_user_retention_cohorts` |
| metrics | Semantic model on sessions: `daily_active_users`, `weekly_active_users`, `total_sessions`, `avg_session_minutes`, `total_messages` |

## How to run locally (DuckDB — no GCP needed)

```bash
# 1. Create a venv and install dbt
python3 -m venv .venv
source .venv/bin/activate
pip install dbt-duckdb duckdb

# 2. Generate the synthetic data (deterministic, seed 42)
python3 scripts/generate_synthetic_data.py
# users: 5000, games: 20, sessions: 60000

# 3. Build + test the dbt project (run from the dbt/ directory)
cd dbt
env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY \
  ../.venv/bin/dbt build --profiles-dir .
env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY \
  ../.venv/bin/dbt test --profiles-dir .
# (The env -u ... is needed in this sandbox: DuckDB chokes on the proxy
# URL in http_proxy. It is a sandbox quirk, not a project bug.)
dbt docs generate --profiles-dir .   # then: dbt docs serve --profiles-dir .

# 4. Export the mart outputs + dashboard JSON (from the repo root)
cd ..
python3 scripts/export_marts.py
# outputs/marts/*.csv, outputs/dashboard_data.json
```

## How to run on BigQuery

1. Copy `dbt/profiles.yml.example` to `dbt/profiles.yml` and fill in
   `YOUR_GCP_PROJECT_ID`. Auth with
   `gcloud auth application-default login` — do **not** commit a
   service-account key (see `.gitignore`).
2. Load the raw CSVs into BigQuery, e.g.:
   ```bash
   bq load --source_format=CSV --autodetect \
     YOUR_GCP_PROJECT_ID:raw.users data/raw/users.csv
   bq load --source_format=CSV --autodetect \
     YOUR_GCP_PROJECT_ID:raw.games data/raw/games.csv
   bq load --source_format=CSV --autodetect \
     YOUR_GCP_PROJECT_ID:raw.sessions data/raw/sessions.csv
   bq load --source_format=CSV --autodetect \
     YOUR_GCP_PROJECT_ID:raw.experiment_assignments data/raw/experiment_assignments.csv
   ```
3. Run dbt against BigQuery:
   ```bash
   cd dbt
   dbt build --target prod --profiles-dir .
   dbt test --target prod --profiles-dir .
   ```

DuckDB vs BigQuery: staging models branch on `target.name` — BigQuery
reads `{{ source('raw', ...) }}`, DuckDB reads the CSVs with
`read_csv_auto`. Date arithmetic is centralised in `dbt/macros/dates.sql`
(`days_between`, `add_days`) because the two engines spell it differently.
Everything downstream of staging is the same SQL on both targets.

## Dashboards

- `dashboard/looker-studio-spec.md` — Looker Studio (free, BigQuery
  connector), 6 charts from the mart tables.
- `dashboard/tableau-spec.md` — Tableau Public, same 6 charts.
- The portfolio site renders the same metrics from
  `outputs/dashboard_data.json` (computed from the mart outputs, not
  invented).

## CI

`.github/workflows/dbt-ci.yml` is included as a reference workflow (in this monorepo layout it does not trigger automatically). It would, on push to `main`:
regenerate data → `dbt build` → `dbt test` → export marts →
upload `outputs/marts/` and `outputs/dashboard_data.json` as artifacts.


## Results — measured from the 2026-11-30 run (synthetic data)

All numbers below come from `outputs/dashboard_data.json`, computed
from the dbt mart outputs of this run. They are synthetic-data
measurements, not real Discord results.

- **Engagement:** 5,000 users, 20 games, 60,000 sessions over 90 days.
  DAU 280–975 (mean 521.5); DAU grows through the window (308 on
  2026-09-01 → 966 on 2026-11-29) as signups accumulate. Avg session
  52.62 min; total messages 777,938.
- **Top game:** Chess Masters Online, 4,623 sessions (followed by
  Mystic Card Duel 4,381 and Tiny Heroes Idle 4,303).
- **Experiment** `game_recommendation_shelf_v1` (assigned 2026-10-15,
  conversion = played the recommended game at least once in the 14
  days after assignment): control 76/2,441 = 3.11%, treatment
  821/2,559 = 32.08%, relative lift **+931.51%**. The lift was
  generated into the sessions by the data generator (treatment users
  were made much more likely to play their recommended game) and then
  measured by the dbt mart — a demonstration of the experimentation
  pipeline, not evidence about any real product. Do not quote the lift
  without that caveat.
- **Retention** (any session 1–7 / 1–30 days after signup, so D30 ≥ D7
  by construction): mean D7 36.79%, mean D30 57.71% across 180 signup
  cohorts (2026-06-02–2026-11-28).

## Verification status

- ✅ Generator runs: 5,000 users, 20 games, 60,000 sessions (seed 42).
- ✅ `dbt build`: **PASS=51 WARN=0 ERROR=0 TOTAL=51** (5 table models,
  6 view models, 40 tests — 37 generic + 3 singular). dbt-core 1.12.7,
  dbt-duckdb 1.11.1, target `dev` (DuckDB). Run 2026-11-30; see
  `docs/run_logs/dbt-build-2026-11-30.md`.
- ✅ `dbt test`: **PASS=40 WARN=0 ERROR=0 TOTAL=40**.
- ✅ Export script runs: 4 mart CSVs (90 / 20 / 2 / 180 rows) +
  `outputs/dashboard_data.json`.
- ✅ Cross-checks after the fix: mart session totals sum to 60,000 =
  raw sessions; total duration 3,157,028 matches in both marts and raw.
- ⚠️ **BigQuery target (`prod`) NOT verified:** no GCP project or
  credentials were created or used; the BigQuery SQL is written to be
  compatible, not proven against BigQuery.
- ⚠️ **BI dashboards are a spec only** (`dashboard/`): no Looker /
  Tableau workbook has been built yet; the portfolio site renders
  `outputs/dashboard_data.json`.
- Fixes applied during the 2026-11-30 build (for the record): Jinja
  removed from `_sources.yml` (dbt does not render Jinja in source
  definitions); staging models re-branched from `target.name` to
  `target.type == 'bigquery'`; ratio metric `avg_session_minutes`
  fixed to reference metrics, not measures; generic-test args nested
  under `arguments:` (8 deprecations → 0); `metricflow_time_spine`
  added (731 days); `parquet` extension removed from both profile
  files (download failure, nothing reads parquet); engagement mart
  `sessions` fixed from `count(*)` (user-days, 46,934) to
  `sum(sessions)` (60,000) — a real undercount caught by verification.
- The dbt models, tests, semantic layer, dashboard specs and CI workflow
  are all written and ready to run; no BigQuery credentials were created
  or used, and nothing here ran on BigQuery.
