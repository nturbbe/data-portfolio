# Tableau Dashboard Spec — Discord Gaming Analytics

**Status: spec only — the dashboard itself has NOT been built yet.**
The portfolio site (built by the parent agent) renders the same metrics
from `outputs/dashboard_data.json`, which is computed from the dbt marts.
This spec is how to recreate the same dashboard in Tableau Public (free)
from the BigQuery mart tables.

## Data source (BigQuery, target `prod`)

Tableau → Connect → Google BigQuery → project
`YOUR_GCP_PROJECT_ID`, dataset `discord_gaming_analytics`:

| Table | Grain | Use for |
| --- | --- | --- |
| `mart_gaming_engagement_daily` | 1 row / day | DAU/WAU trend, session minutes |
| `mart_game_performance` | 1 row / game | Top games |
| `mart_user_retention_cohorts` | 1 row / cohort date | Retention D7/D30 |
| `mart_experiment_results` | 1 row / group | A/B conversion |

For the local DuckDB run, export the same tables from `outputs/marts/*.csv`
and connect Tableau Public to those CSVs / a Google Sheet as a stop-gap;
the BigQuery tables are the canonical source.

## Dimensions and measures

- Dimensions: `session_date`, `game_name`, `genre`, `platform`,
  `experiment_group`, `cohort_date`
- Measures: `dau`, `sessions`, `total_duration_minutes`,
  `avg_session_minutes`, `conversion_rate`, `retention_d7_rate`,
  `retention_d30_rate`

## Worksheets / dashboard (6 charts)

1. **DAU Trend** — line chart, `session_date` (day) × `SUM(dau)`,
   2026-09-01–2026-11-29.
2. **WAU Trend** — line chart, `session_date` truncated to week ×
   distinct users (use a weekly roll-up; do not sum DAU across days).
3. **Top Games** — horizontal bar, `game_name` × `total_sessions`
   and `total_duration_minutes`, top 10, coloured by `genre`.
4. **Avg Session Minutes** — line chart by day + 7-day moving average
   (table calculation: WINDOW_AVG).
5. **Retention Cohorts** — heatmap, `cohort_date` (rows) ×
   `retention_d7_rate` / `retention_d30_rate` (columns, colour = rate).
6. **Experiment Results** — bar chart, `experiment_group` ×
   `conversion_rate`, labels show `users_assigned` / `users_converted`.
   Add a text annotation: synthetic data, effect is generated, not real.

## Filters / parameters

- Date range filter on `session_date` (applies to sheets 1, 2, 4)
- Genre filter on `genre` (sheet 3)
- Experiment group filter (sheet 6)

## How to build it

1. In BigQuery, confirm the four mart tables exist (`dbt build --target prod`).
2. Tableau Desktop / Public → Connect to BigQuery → add the four tables,
   join on `session_date` / `game_id` only where needed (keep the marts
   as separate data sources per worksheet to avoid fan-out).
3. Build the six worksheets above, combine into one dashboard.
4. Publish to Tableau Public, add the link to the portfolio site and README.
