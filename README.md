# Mia Chiu — Data Engineering Portfolio

**All projects in this repository are synthetic-data side projects built for
portfolio purposes. They are not production experience and not work
experience.** Every dataset was generated deterministically (seed 42, or a
per-date seed for the streaming project); no real company, patient, or
customer data is used, and no project is affiliated with the company whose
job posting inspired it. Where a tool was only modeled or design-tested
(Snowflake, BigQuery, Databricks, SSIS), the project README says so
explicitly — nothing here claims a production run that did not happen.

Production background (real work, not in this repo): Data Engineer at the
California Department of Toxic Substances Control (DTSC), Nov 2023–present —
Azure Data Factory / Python / SQL, 20+ ETL pipelines processing 10M+
records/day, plus a production LLM + OCR document pipeline (~100
documents/day). BS Computer Science, UC Irvine, 2023.

Contact: rose4353100@gmail.com ·
[linkedin.com/in/yilingchiu](https://www.linkedin.com/in/yilingchiu)

## Projects

| Project | What it is | Stack | Verified run evidence |
| --- | --- | --- | --- |
| [Streaming Lakehouse + Airflow](streaming-lakehouse-synthetic/README.md) | Partitioned event log → checkpointed micro-batch → idempotent silver merge → gold aggregates, orchestrated by a real Airflow DAG | Python, Apache Airflow 2.10.5 (local), Terraform sketch (not applied) | DAG actually executed locally: 965 events → 287 silver orders, 6/6 tasks success; retry demo (UP_FOR_RETRY → success), 3-day backfill all success, idempotent re-run byte-identical (SHA-256), DQ gate fails the run on bad data; 14/14 tests. Evidence: [docs/run_evidence.md](streaming-lakehouse-synthetic/docs/run_evidence.md) |
| [Benchling-style Biotech SaaS Analytics](benchling-biotech-analytics/README.md) | Product/GTM/AI-telemetry analytics for a fictional biotech SaaS, semantic layer included | dbt (DuckDB locally, Snowflake-modeled — Snowflake not executed), Airflow DAG structure-tested only | dbt build 68/68, dbt test 53/53, DAG structural tests 10/10; 30,000 events, 2,000 AI runs, eval pass rate 89.4% (synthetic) |
| [Discord-style Gaming Analytics](discord-gaming-analytics/README.md) | Gaming engagement, retention cohorts, and A/B experiment measurement | dbt (DuckDB locally, BigQuery target documented — not executed), semantic layer, CI workflow | dbt build 51/51, dbt test 40/40; 5,000 users, 60,000 sessions; experiment lift is generator-injected and labeled as such |
| [SFPUC-style City Finance Analytics](sfpuc-city-finance-analytics/README.md) | Budget-vs-actual, capital spend, grants, and vendor payments with financial reconciliation controls | dbt + DuckDB, Python reconciliation | dbt build 77/77, dbt test 58/58, pytest 14/14; reconciliation controls 6/6 passed |
| [Stripe-style Payments Analytics](stripe-payments-analytics/README.md) | Payment outcomes, refunds/disputes, and fraud-rule flags mirrored in Python and SQL | dbt + DuckDB, Python fraud rules | dbt build 42/42, dbt test 31/31, pytest 12/12; Python-vs-SQL flag agreement 399/400 on a sample; 12,344 payment attempts |
| [UCSF Health Operations Analytics](ucsf-health-operations-analytics/README.md) | Hospital unit census, staffing, encounters, and charge reconciliation for a fictional hospital | dbt + DuckDB, Spark-equivalent local pipeline (PySpark/Databricks designed, not executed), Power BI/Tableau Pulse specs | dbt build 56/56, dbt test 46/46, pytest 8/8; 3,000 encounters, charge reconciliation 100% (3,000/3,000), zero PHI columns |
| [Biosignal Longitudinal Analytics](biosignal-longitudinal-analytics/README.md) | Wearable-style heart-rate/SpO2 validation and longitudinal visit completeness | Python, dbt + DuckDB, R | dbt build 55/55 (44 data tests), pytest 13/13; 40 fictional subjects, 3 visits each |
| [UCSF AI Engineer Projects](ucsf-ai-engineer-projects/README.md) | Two projects: clinical-operations LLM extraction/eval API, and a real-time operations signal monitor with drift detection | Python, FastAPI, LLM eval harness, streaming scorer | Unit tests 6/6 + 8/8; FastAPI smoke test passed; 120 synthetic notes, 1,344 stream events, 85 alerts. Docker image written but not built; dashboard is a spec |

## How to run

Each project folder has its own README with exact commands. In general:
generate the synthetic data first (deterministic, seed 42), then run the dbt
build / tests / pipeline from that folder. Large generated CSVs are not
committed to this repo — the generator scripts recreate them byte-for-byte.
Local runs use DuckDB; no cloud account, warehouse, or API key is needed.

## Honest scope

- dbt projects were executed on **DuckDB locally**. Snowflake / BigQuery /
  Databricks targets are modeled and documented, **not executed**.
- The streaming project's Airflow DAG was **executed locally**
  (SequentialExecutor + SQLite). That demonstrates DAG design, retries,
  backfill, idempotency, and DQ gating — not operating a production Airflow
  cluster. Other projects' DAGs are structure-tested only, as their READMEs
  state.
- Dashboards are specs plus exported JSON/CSV data, not published BI
  workbooks, unless a project README says otherwise.
- All metrics are measurements on synthetic data, reported with their
  generator caveats in each project README.
