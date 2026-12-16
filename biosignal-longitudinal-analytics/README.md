# Biosignal Longitudinal Analytics — Side Project

**SIDE PROJECT — SYNTHETIC DATA ONLY. Not work experience, not
production experience, not real patient data, not affiliated with
UCSF. No PHI: fictional subjects SUBJ-001–SUBJ-040, no names, no
dates of birth, no calendar dates (time is relative study_day
0 / 90 / 180).**

A small, verifiable portfolio project built to demonstrate the skills
in the UCSF **Research Data Analyst — Biosignal (87346BR)** and
**Neurology Data Engineer (78199BR)** postings: time-series signal
processing, R longitudinal-data validation/management, SQL/noSQL-style
mart modeling, HIPAA-aware handling, and clinical/research data
quality. It extends Mia Chiu's real background — NSF Data Science
Fellow (Jan–Aug 2023), R time-series neural modeling on
biosignal-type data; Data Engineer at DTSC (Nov 2023–present), 20+
ETL pipelines, 10M+ records/day, Azure Data Factory / Python / SQL,
Power BI / Tableau, data-quality frameworks — without inventing any
new experience. **No MATLAB is claimed anywhere in this project** (she
does not have it); no MATLAB sample is included.

## What gap each piece covers

| Target gap | Where it is covered |
| --- | --- |
| Time-series signal processing | `biosignal/processing.py` — interpolation, 5-point median filter, 5-s rolling mean, 30-s epoch features (mean/SD HR, RMSSD-like variability, SpO2) |
| R longitudinal-data validation / management | `R/longitudinal_validation.R` — per-subject visit completeness, per-visit summaries, mixed-model-ready tidy table (base R only). **Not executed here** — see below |
| SQL / mart modeling | `dbt/` — staging → intermediate → 3 marts on DuckDB, 44 data-quality tests |
| HIPAA-aware handling | Synthetic IDs only, relative study days, minimum-necessary fields, de-identification notes in `data/README.md` and below |
| Clinical/research data quality | Validation rules (range, jumps, duplicates, gaps, flatlines) in `biosignal/processing.py`, per-session `validation_summary.csv`, dbt tests |

## What was built

Synthetic cohort (fixed seed 42, deterministic generator
`biosignal/generate.py`):

- 40 fictional subjects, 3 planned visits each (study_day 0 / 90 / 180)
- 112 completed visits / 8 missed by design (visit 2 missed for
  SUBJ-037, SUBJ-038; visit 3 missed for SUBJ-035–SUBJ-040)
- 112 sessions × 600 samples at 1 Hz (10 min each): heart-rate and
  SpO2-like waveforms with deliberate defects — single-sample spikes,
  dropout segments (missing values), flatline segments, duplicated
  timestamps
- Grain: subject → visit → session → 30-second epoch

| Layer | Artefact |
| --- | --- |
| Generator | `biosignal/generate.py`, `scripts/generate_data.py` → `data/raw/*.csv` |
| Processing / validation | `biosignal/processing.py`, `scripts/process_signals.py` → `data/processed/samples_clean.csv`, `epochs.csv`, `validation_summary.csv` |
| Longitudinal summaries | `scripts/longitudinal_summary.py` (Python equivalent of the R script) → `outputs/r_*.csv` |
| R | `R/longitudinal_validation.R` — **not executed here** (see below) |
| dbt (DuckDB) | `dbt/models/staging` (7 views), `intermediate` (2 views), `marts` (3 tables) |
| Tests | `tests/` (pytest), `dbt/tests/` + schema tests (dbt) |

## How to run

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/generate_data.py     # data/raw/*.csv
.venv/bin/python scripts/process_signals.py   # data/processed/*.csv, outputs/metrics.json
.venv/bin/python scripts/longitudinal_summary.py  # outputs/r_*.csv
.venv/bin/python -m pytest tests/ -q
cd dbt && ../.venv/bin/dbt build --profiles-dir .   # run from dbt/ (views use relative CSV paths)
```

R (needs a machine with R installed — base R only, no packages):

```bash
Rscript R/longitudinal_validation.R
```

## Results — measured from the 2026-11-30 run (synthetic data)

All numbers below come from `outputs/metrics.json`, the pytest run,
the `dbt build` output, and DuckDB queries against the built marts.
They are synthetic-data measurements, not real clinical results.

**Cohort / completeness**

- Subjects: 40; visits planned 120, completed 112, missed 8 —
  visit completeness **93.33%**
- Subjects with all 3 visits: 34 / 40; 4 subjects at 66.7% (2 of 3),
  2 subjects at 33.3% (1 of 3)
- Sessions: 112; raw sample rows 67,236 → clean 67,200 after removing
  **36 duplicated timestamps**; epochs (30 s): **2,240**

**Signal quality (67,200 clean samples)**

- Good 96.6%, dropout 2.34%, artifact 0.49%, flatline 0.57%
- Missing heart-rate values: 1,599 (all inside dropout segments)
- Mean heart rate 73.47 bpm (epoch means range 59.33–85.56);
  mean SpO2 97.54%; mean RMSSD-like variability 1.03 bpm
  (computed on the median-filtered series, not the rolling-mean
  smoothed one — see caveats); mean epoch % good 96.6%
- Per-visit mean HR: visit 1, 73.22 bpm (n=40); visit 2, 73.49 (n=38);
  visit 3, 73.72 (n=34). Per-visit mean SpO2: 97.53 / 97.51 / 97.58.
  Per-arm mean HR: control 72.59 (57 subject-visits), intervention
  74.36 (55 subject-visits) — generator-drawn, not a real effect.

**Validation flags**

- Heart-rate out of range (30–200 bpm): **0**; SpO2 out of range
  (70–100%): **0**
- Implausible jumps (>30 bpm in 1 s): 643 flags, in 112 / 112 sessions
  (each injected spike produces an up- and a down-jump, plus jumps
  around dropout edges)
- Flatline flags: 120, in 30 / 112 sessions
- Timestamp-gap flags (>5 s): **0 in 0 / 112 sessions** — timestamps
  stay continuous; the missingness is value-level dropout, not
  missing timestamps (see caveats)
- Session quality bands (dbt mart): high 100 sessions, acceptable 12,
  review 0

**Tests — all run for real, 2026-11-30**

- pytest: **13 passed, 0 failed** (`tests/test_generate.py`,
  `tests/test_processing.py`)
- dbt build: **55 / 55 PASS, 0 errors** — 11 models (3 mart tables +
  8 views) and **44 data tests passed**, including 4 custom singular
  tests (no out-of-range epoch HR, pct_good in [0, 1], completeness
  in [0, 100], unique session × epoch grain). One dbt deprecation
  warning only (MissingArgumentsPropertyInGenericTest, 10
  occurrences); no failures.
- Mart row counts verified in DuckDB: `mart_cohort_epoch` 2,240 rows,
  `mart_subject_longitudinal` 112 rows, `mart_signal_quality` 112 rows.

**Environment used for the run:** Python 3.12.3, pandas 2.1.4,
numpy 1.26.4, scipy 1.11.4, DuckDB 2.0.1, pytest 8.3.4,
dbt-core 1.12.7, dbt-duckdb 1.11.1.

## R status — read this before citing the R script

**R is not installed in the environment where this project was built
(verified 2026-11-30: `which R` / `which Rscript` return nothing), so
`R/longitudinal_validation.R` was NOT executed here and none of its
outputs are claimed as R-run results.** The script is a portfolio
artifact (base R only, no extra packages) showing the longitudinal
validation work. The equivalent validation *was* executed, in Python:
`scripts/longitudinal_summary.py` implements the same three outputs —
per-subject visit completeness, per-subject/per-visit summaries, and
a mixed-model-ready tidy table (one row per subject × completed
visit, 112 rows) — and wrote `outputs/r_longitudinal_summary.csv`,
`outputs/r_visit_completeness.csv`, and `outputs/r_mixed_model_ready.csv`.
Run the R script on a machine with R to reproduce those files natively.

## HIPAA-aware handling (synthetic-data design)

- No real identifiers anywhere: subject IDs are `SUBJ-001`–`SUBJ-040`;
  no names, MRNs, dates of birth, or calendar dates. Age is a decade
  band only; time is a relative study day.
- Minimum-necessary fields: the only subject attributes are sex,
  age band, and study arm — nothing a re-identification would need.
- The pipeline treats the synthetic data as if it were regulated:
  validation flags and quality bands are computed before any
  aggregation, and the mart grain (epoch, not raw sample) is the
  analysis-ready, least-granular form downstream consumers get.
- This is a design demonstration on synthetic data, not a claim of
  HIPAA compliance work or of access to real clinical data.

## Caveats / limitations (reported as measured)

- The waveforms are synthetic 1 Hz heart-rate/SpO2 traces, not real
  PPG/ECG. RMSSD here is an illustrative successive-difference
  statistic on a 1 Hz synthetic series, not clinical HRV (which needs
  beat-to-beat intervals).
- Gap detection found 0 gaps because the generator keeps timestamps
  continuous through dropouts; a real wearable feed would also need
  timestamp-gap handling, and the detector for it is implemented and
  unit-tested (`detect_gaps`), just not triggered by this dataset.
- The median filter removes single-sample spikes before feature
  extraction, so epoch means are spike-free while the raw jump flags
  still record the spikes — that split is intentional (detect, then
  clean, then measure).
- Per-arm / per-visit differences are generator noise (baseline HR
  drawn per subject); with 40 synthetic subjects there is no real
  effect to claim.
- The Airflow/DAG orchestration and BI dashboard from the sibling
  projects were deliberately left out to keep this project small and
  focused; the dbt models are the orchestration-ready layer.
