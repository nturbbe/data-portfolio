{% docs __overview__ %}
# Discord Gaming Analytics — dbt project

**Side project, synthetic data.** All data is invented by
`scripts/generate_synthetic_data.py` (seed 42). It is not real Discord
data and must never be presented as production or work experience.

## What it covers (Discord Data Engineer, Gaming squad)

- Well-modelled, tested, documented datasets in BigQuery using dbt
- User-to-game signals: users, games, sessions, messages, voice
- Experimentation: `game_recommendation_shelf_v1` A/B test
- Semantic layer: shared DAU / WAU / session-length definitions
- Data-quality tests, monitoring-ready marts, documentation

## Layers

- **staging** — cleaned raw tables, one view per source CSV / BigQuery table
- **intermediate** — `int_user_daily`, `int_user_game_daily`
- **marts** — `mart_gaming_engagement_daily`, `mart_game_performance`,
  `mart_experiment_results`, `mart_user_retention_cohorts`
- **metrics** — semantic model on sessions + DAU / WAU / avg session minutes

## Targets

- `dev` (default): DuckDB, reads `../data/raw/*.csv`, no credentials
- `prod`: BigQuery, sources in `raw.*` — see `profiles.yml.example`
{% enddocs %}
