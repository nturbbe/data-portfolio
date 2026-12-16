# Portfolio blurb — Discord Gaming Analytics (synthetic)

**Title:** Gaming Analytics — dbt + BigQuery/DuckDB, Experimentation (synthetic)

**One-liner:** A dbt analytics pipeline in the shape of Discord's Gaming
squad data work: synthetic gaming sessions modelled for engagement,
game performance, experimentation, and retention, with a semantic
layer and Looker/Tableau dashboard specs.

**What it demonstrates (mapped to the Discord Data Engineer, Gaming
squad posting, job 8942144002, $160,000–$200,000):**
- Well-modelled, tested, documented datasets in dbt — 4 staging, 2
  intermediate, 4 mart models, plus a dbt Semantic Layer (`metrics.yml`:
  DAU / WAU / avg session minutes) with a day-grain time spine.
- Experimentation data model: `mart_experiment_results` for the
  `game_recommendation_shelf_v1` A/B test (conversion = played the
  recommended game within 14 days of assignment).
- Data quality: 40 dbt tests (37 generic + 3 singular), all passing;
  docs-ready models.
- BI: Looker Studio and Tableau specs (6 charts each) in `dashboard/`;
  the portfolio site renders the same metrics from
  `outputs/dashboard_data.json`.

**Measured results (2026-11-30 run, synthetic seed-42 data — not real
Discord data):**
- `dbt build` 51/51 pass, `dbt test` 40/40 pass (DuckDB target;
  BigQuery target not executed — no GCP account).
- 5,000 users, 20 games, 60,000 sessions over 90 days;
  DAU 280–975 (mean 521.5); avg session 52.62 min.
- Top game: Chess Masters Online, 4,623 sessions.
- Experiment: control 3.11% vs treatment 32.08% conversion,
  relative lift +931.51% — generated into the synthetic data by design
  and then measured by the mart; a pipeline demonstration, not a real
  product result.
- Retention (any session 1–7 / 1–30 days after signup):
  mean D7 36.79%, mean D30 57.71% across 180 signup cohorts.

**Honest labels (keep on the portfolio page):**
- Personal side project on fully synthetic data (seed 42). Not
  production experience, not work experience, not real Discord data.
- BigQuery target never executed. BI dashboards are written specs, not
  built workbooks.
- The +931.51% experiment lift was built into the synthetic data by the
  generator — quote it only with that caveat.
- Retention is "any session within N days of signup", so D30 ≥ D7 by
  construction; it is not classic day-N retention.

**Links / paths (for the portfolio page):**
- Repo: `discord-gaming-analytics/` (dbt project, dashboard specs,
  `outputs/dashboard_data.json`, run log in
  `docs/run_logs/dbt-build-2026-11-30.md`)
- Role: Discord Data Engineer, Gaming squad, job 8942144002
  (https://job-boards.greenhouse.io/discord/jobs/8942144002)
