# Portfolio blurb — Benchling-style Biotech SaaS Analytics (synthetic)

**Title:** Biotech SaaS Analytics — Snowflake + dbt + Airflow (synthetic)

**One-liner:** A dbt + Airflow analytics pipeline in the shape of
Benchling's AIDE data work: product, Salesforce-shaped GTM, and AI-agent
telemetry modelled in Snowflake-style dbt, with event-taxonomy
governance, a metrics layer, and a self-service BI spec.

**What it demonstrates (mapped to the Benchling Data Engineer posting):**
- End-to-end ELT into Snowflake, modelled with dbt — 6 staging, 3
  intermediate, 4 mart models, plus a dbt Semantic Layer
  (`metrics.yml`, 10 metrics) with a day-grain time spine.
- Production standards: 53 dbt tests (all passing), Airflow DAG with
  retries/SLA and a DQ gate that blocks dashboard refresh on failure,
  schema versioning via dbt docs.
- Governance: Snowflake RBAC role design, PII boundary at staging
  (marts carry no contact fields), event-taxonomy governance with a
  quarantine-not-drop rule, warehouse cost/performance notes.
- AI data foundation: an AI-telemetry mart (eval pass rate, tokens,
  cost per run, latency by agent) — the governed, trustworthy data an
  internal AI-agent rollout depends on.

**Measured results (2026-11-30 run, synthetic seed-42 data — not real
Benchling/Salesforce data):**
- `dbt build` 68/68 pass, `dbt test` 53/53 pass (DuckDB target; Snowflake
  target not executed — no account).
- DAU 127–150 (mean 138.2) over 90 days; 30,000 product events.
- R&D throughput: 4,169 experiments created / 3,067 completed (73.6%).
- AI telemetry: 2,000 runs, eval pass rate 89.4%, $0.0311/run
  ($62.21 total, 6,697,135 tokens).
- GTM: open pipeline $94,308,000; closed-won $15,618,000.
- Account health: healthy 15 / watch 13 / at-risk 12 (of 40 accounts).

**Honest labels (keep on the portfolio page):**
- Personal side project on fully synthetic data (seed 42). Not
  production experience, not work experience, not affiliated with
  Benchling, and not real Benchling or Salesforce data.
- Airflow DAG is code + structural tests (10/10) only — never executed
  by a scheduler. Snowflake target never executed. BI dashboards are a
  written spec, not built workbooks.
- WAU is flat at 169 every week because the generator activates all
  users weekly — reported as measured, not as a real adoption signal.
  GTM coverage uses quarterly quota / 3 (documented approximation);
  May–June coverage is null, November is a partial month.

**Links / paths (for the portfolio page):**
- Repo: `benchling-biotech-analytics/` (dbt project, Airflow DAG,
  docs, dashboard spec, `outputs/dashboard_data.json`)
- Role: Benchling Data Engineer, AIDE (AI & Data Engineering),
  San Francisco hybrid, published 2026-11-18
  (https://jobs.ashbyhq.com/benchling/c97e5668-29ee-4810-b7cc-35331ac123f5)
