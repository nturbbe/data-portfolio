# Looker Studio Dashboard Spec — Discord Gaming Analytics

**Status: spec only — the dashboard itself has NOT been built yet.**
The portfolio site (built by the parent agent) renders the same metrics
from `outputs/dashboard_data.json`, which is computed from the dbt marts.
This spec is how to recreate the same dashboard in Looker Studio (free)
from the BigQuery mart tables.

## Data source (BigQuery, target `prod`)

Connect Looker Studio → BigQuery connector → project
`YOUR_GCP_PROJECT_ID`, dataset `discord_gaming_analytics`:

| Table | Grain | Use for |
| --- | --- | --- |
| `mart_gaming_engagement_daily` | 1 row / day | DAU/WAU trend, session minutes |
| `mart_game_performance` | 1 row / game | Top games |
| `mart_user_retention_cohorts` | 1 row / cohort date | Retention D7/D30 |
| `mart_experiment_results` | 1 row / group | A/B conversion |

For the local DuckDB run, the same tables exist in `dev.duckdb` and are
exported as CSVs in `outputs/marts/` — upload those CSVs to BigQuery
(`bq load`) or connect Looker Studio to the CSVs via Google Sheets
as a stop-gap; the BigQuery tables are the canonical source.

## Dimensions and measures

- Dimensions: `session_date`, `game_name`, `genre`, `platform`,
  `experiment_group`, `cohort_date`
- Measures: `dau`, `sessions`, `total_duration_minutes`,
  `avg_session_minutes`, `conversion_rate`, `retention_d7_rate`,
  `retention_d30_rate`
- Semantic-layer equivalents (see `dbt/models/metrics/metrics.yml`):
  DAU = `daily_active_users`, WAU = `weekly_active_users`,
  avg session = `avg_session_minutes`

## Charts (6)

1. **DAU trend** — time series, `session_date` (day) × `dau`,
   90-day window 2026-09-01–2026-11-29.
2. **WAU trend** — time series, `session_date` aggregated to week ×
   distinct users (or weekly roll-up of the daily mart).
3. **Top games by DAU / session minutes** — bar chart from
   `mart_game_performance`, sorted by `total_sessions` desc, top 10.
4. **Session length distribution** — `avg_session_minutes` by day,
   with a 7-day moving average (calculated field in Looker Studio).
5. **Retention cohorts** — heatmap / table, `cohort_date` ×
   `retention_d7_rate` and `retention_d30_rate`.
6. **Experiment results** — bar chart, `experiment_group` ×
   `conversion_rate`, with `users_assigned` and `users_converted`
   as tooltips. Add a text box with the caveat: synthetic data,
   effect is generated, not real Discord data.

## Filters

- Date range: `session_date`
- Genre: `genre`
- Experiment group: `experiment_group` (chart 6 only)

## How to build it

1. In BigQuery, confirm the four mart tables exist (`dbt build --target prod`).
2. Looker Studio → Create → Data source → BigQuery → select each mart table.
3. Create the six charts above, using the dimensions/measures listed.
4. Share the report link and add it to the portfolio site and README.
