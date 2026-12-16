# UCSF Health Operations Analytics — Side Project

> **SIDE PROJECT — SYNTHETIC DATA ONLY. Not work experience, not
> production data, not real patient data.** Built by Mia Chiu
> (Data Engineer, BS CS UC Irvine 2023; DTSC Nov 2023–present,
> 20+ ETL pipelines, 10M+ records/day) as a portfolio project
> demonstrating the skills in the **UCSF Data Engineer, EIA
> (Job 6939)** and **UCSF IT Workforce Analyst** postings.
> Never present this as work experience. Never edit a resume
> from this project.

## What gap each piece covers
| Target skill | Where it lives here |
|---|---|
| Databricks / Spark | `notebooks/databricks_health_ops_pipeline.py` (Databricks notebook, **designed for Databricks, NOT executed there**) + `scripts/spark_pipeline.py` (PySpark-shaped pipeline, actually run locally as a Spark-equivalent — see engine note) |
| dbt + data-quality testing | `dbt/` — staging → intermediate → marts, DuckDB locally; Databricks target documented in `profiles.yml.example` (not executed) |
| Power BI / Microsoft Data Fabric | `dashboard/powerbi_data_fabric_spec.md` — semantic model, DAX measures, alerts |
| Tableau Pulse | `dashboard/tableau_pulse_spec.md` — 10 Pulse metrics + alert rules |
| SSIS | `docs/ssis_design.md` — package design, **DESIGN ONLY, NOT executed** (SSIS cannot run on Linux) |
| Epic Clarity / HIPAA-aware handling | `docs/data_governance_hipaa.md` + PHI-column guard enforced in code and tests; encounters are synthetic `ENC-…` IDs, no names/MRNs/DOBs |
| Healthcare-operations governance | `docs/data_governance_hipaa.md`, audit/reconciliation checks in the pipeline and dbt tests |

## What was built
Fictional hospital "Fictional General Hospital", 8 units, 90 days
(2026-09-01 – 2026-11-29), deterministic generator (seed 42):

- **8 units** (ED, ICU, Med-Surg A/B, Telemetry, Step-Down,
  Oncology, Orthopedics)
- **720 census rows** (unit × day), **3,600 staffing rows**
  (unit × role × day; roles RN, CNA, Tech, Therapist, Pharmacist)
- **3,000 synthetic encounters** (Epic Clarity-style grain) and
  **11,991 charge lines** (2–6 per encounter)

Pipeline: synthetic CSVs → Spark-equivalent pipeline (census ⨝
staffing; charge reconciliation) → dbt staging → intermediate →
3 marts → exported CSVs + dashboard JSON.

## How to run
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt        # dbt-duckdb, duckdb, pytest, pandas

python3 scripts/generate_synthetic_data.py   # deterministic, seed 42
python3 scripts/spark_pipeline.py            # Spark-equivalent local run
python3 -m pytest tests/ -v                  # 8 pytest tests

cd dbt
env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY \
  dbt build --profiles-dir .                # models + tests
env -u http_proxy -u https_proxy -u HTTP_PROXY -u HTTPS_PROXY \
  dbt test --profiles-dir .                 # tests only
cd ..
python3 scripts/export_marts.py             # outputs/marts/*.csv + dashboard_data.json
```
(The proxy vars are unset for dbt because DuckDB's extension
installer cannot parse this sandbox's proxy URL; no extension is
needed — the `parquet` extension was removed from the profile.)

## REAL measured results (from actually-run outputs — 2026-11-30)
- **Generator**: units 8, census_daily 720, staffing_daily 3,600,
  encounters 3,000, charges **11,991**. Re-runs are byte-identical
  (pytest determinism test).
- **Spark-equivalent pipeline** (`scripts/spark_pipeline.py`):
  engine `pandas-local (Spark-equivalent)`, `spark_available: false`,
  `databricks_executed: false`; rows in 720 / 3,600 / 3,000 / 11,991;
  rows out: unit_daily_ops 720, encounter_summary 3,000;
  **charge reconciliation mismatches: 0**; PHI columns found: none.
- **pytest**: **8 passed, 0 failed** (`tests/test_pipeline.py`).
- **dbt build**: **PASS=56, WARN=0, ERROR=0** — 3 table models,
  7 view models, **46 data tests** (incl. 4 custom singular tests:
  occupancy in range, charges reconcile, LOS valid,
  census arithmetic).
- **dbt test (standalone)**: **PASS=46, WARN=0, ERROR=0**.
- **Mart row counts**: `mart_unit_occupancy_daily` 720,
  `mart_workforce_daily` 3,600, `mart_encounter_summary` 3,000.

## Key measured metrics (from the mart outputs)
| Metric | Value |
|---|---|
| Avg bed occupancy (90 d) | **74.01%** (max day-unit 87.5%) |
| Patient days | **15,188** |
| Admissions / discharges | **2,581 / 2,597** |
| Worked hours (all roles) | **158,634.8** |
| Overtime share | **4.76%** (7,547.2 OT hours) |
| Agency hours | **6,438.3** |
| Hours per patient day | **10.44** |
| Avg length of stay | **3.28 days** |
| Total charges | **$45,328,143.69** |
| Avg charge / encounter | **$15,109.38** |
| Charge reconciliation rate | **100% (3,000 / 3,000)** |
| Highest-occupancy unit | Emergency Department, **80.56%** |
| Lowest-occupancy unit | Oncology, **68.08%** |
| Largest workforce role | RN, **76,520.1** worked hours |
| Largest payer cohort | Medicare, **996** encounters, avg LOS 3.11 d |

## What was NOT run (honest scope)
- **Databricks**: no workspace was available. The notebook is a
  design artifact; the Databricks dbt target is documented only.
- **PySpark on a JVM**: no Java on this VM, so `pyspark` could not
  run; the pipeline ran as a labeled Spark-equivalent local run
  with identical transform logic.
- **SSIS**: design only; SSIS cannot run on Linux.
- **Power BI / Tableau Pulse**: specs with real computed metrics;
  nothing was published to a live BI service.

## Layout
```
scripts/    generate_synthetic_data.py, spark_pipeline.py, export_marts.py
data/raw/   synthetic CSVs (seed 42) + README
dbt/        dbt_project.yml, profiles.yml(.example), models/{staging,
            intermediate,marts}, tests/ (4 custom), macros/, docs/
notebooks/  databricks_health_ops_pipeline.py (Databricks notebook)
dashboard/  powerbi_data_fabric_spec.md, tableau_pulse_spec.md
docs/       ssis_design.md, data_governance_hipaa.md
tests/      pytest suite (8 tests)
outputs/    curated/ (pipeline outputs + run_summary.json),
            marts/ (exported mart CSVs), dashboard_data.json
```
