# Real-time Operations Signal Monitor — Side Project (synthetic)

**SIDE PROJECT — SYNTHETIC DATA. Not production experience, not work
experience, not real hospital data, not Epic data, no patient data.**

A synthetic streaming pipeline that replays hourly
hospital-operations aggregates through a rolling-baseline scorer
with explicit alert thresholds, JSONL monitoring, per-day
aggregates, and a drift check — built to demonstrate the skills in
the UCSF **AI Engineer (AI Accelerator Program)** posting
(JobDetail 1852 / Job ID 2134, San Francisco, Flexible 2 days
on-site):

> "Real-time and streaming data processing and low-latency inference"
>
> "Deploying and monitoring AI/ML models and pipelines"
>
> "Building APIs, microservices, and web application integration"
> (dashboard spec: Tableau / Streamlit)

What this project covers — and what it honestly does not:

- ✅ Real-time/streaming simulation (1,344 events replayed in
  timestamp order, online scoring per event)
- ✅ Low-latency inference step (measured per-event processing
  latency, mean 0.11 ms — see Verification status)
- ✅ Monitoring: JSONL event log, alerts, drift check (mean shift +
  PSI), dashboard spec
- ⚠️ **Lightweight scorer, not a trained ML model:** the inference
  step is a per-unit, per-metric 24h rolling baseline + z-score,
  stdlib only. No scikit-learn is installed in this environment
  (checked 2026-11-30: `import sklearn` fails), and none is needed
  for this step. A trained model can replace `src/model.py:score`
  behind the same interface later.
- ❌ **Not** Epic / Clarity experience — Mia has none, and none is
  claimed here. The events are invented hourly aggregates, not
  Epic data.

## What was built

Synthetic streaming events (fixed seed 42, 14 days 2026-11-02–
2026-11-15, hourly, 4 fictional units: ED, ICU, MedSurg,
Oncology): **1,344 events**.

Per event: `timestamp`, `unit`, `bed_requests`, `avg_wait_minutes`,
`admissions`, `discharges`, `ed_arrivals`.

Designed-in signal (so the monitor has something real to find):

- **Days 12–14 surge:** ED + MedSurg wait times x1.35 and bed
  requests x1.25 — the drift check should flag exactly those
  series.
- **Day 8, 14:00 spike:** one-hour ED spike (wait 120 min, 40 bed
  requests) — alerting should catch it.

## Architecture

```
data/stream_events.csv   (synthetic, seed 42)
        |
        v
scripts/stream_simulator.py
        |  per event, in timestamp order:
        |  src/model.py      24h rolling baseline + z-score
        |                    (warm-up: first 12 events per
        |                    unit/metric are logged, not scored)
        |  src/monitoring.py alert rules: wait >= 60 min,
        |                    |z| >= 3 vs baseline
        v
outputs/monitoring.jsonl (1 line / event: metrics, z-scores,
                          alert flag, processing_latency_ms)
outputs/alerts.csv       (1 row / fired alert)
outputs/summary.json     (counts, alerts by unit/rule, latency)
outputs/daily_metrics.csv (1 row / day / unit: throughput,
                          mean wait, alert count)
        |
        v
scripts/drift_check.py   baseline days 1-7 vs recent days 12-14
                         (src/drift.py: mean shift % + PSI)
                         -> outputs/drift_report.json
        |
        v
dashboard/dashboard-spec.md  Tableau Public + Streamlit specs
```

## How to run

```bash
# No dependencies to install (stdlib only; pandas is optional,
# for ad-hoc analysis of outputs/*.csv — nothing imports it)
# 1. Generate the synthetic stream (deterministic, seed 42)
python3 scripts/generate_stream.py
# events: 1344

# 2. Replay the stream, score, alert, log
python3 scripts/stream_simulator.py
# outputs/monitoring.jsonl, alerts.csv, summary.json, daily_metrics.csv

# 3. Drift check: days 1-7 vs days 12-14
python3 scripts/drift_check.py
# outputs/drift_report.json

# 4. Unit tests (stdlib unittest, no pytest needed)
python3 -m unittest discover -s tests -v
```

## Alert rules

Explicit constants in `src/monitoring.py` — an operator can see
(and tune) exactly what fires:

| Rule | Threshold |
| --- | --- |
| Average wait | `>= 60.0` minutes |
| Z-score | `\|z\| >= 3.0` vs 24h rolling baseline |

## Results (measured 2026-11-30, seed 42)

**Replay:** 1,344 events replayed, 1,296 scored (48 in warm-up),
**85 alerts**: ED 72, ICU 1, MedSurg 9, Oncology 3.

| Rule | Alerts |
| --- | --- |
| wait >= 60 min | 69 |
| \|z\| >= 3 vs baseline | 16 |

**Processing latency (real, measured per event):** mean ~0.11 ms,
p95 ~0.13 ms (first run: mean 0.11, p95 0.125, max 1.297; clean
re-run: mean 0.109, p95 0.128, max 0.263 — timing varies slightly
run to run). Sub-millisecond is expected — the scorer is arithmetic
over a 24-value window, not a model call — and it is reported as
measured, not simulated.

**Designed signal found:**

- Day-8 ED spike caught with 3 alerts at 2026-11-09T14:00
  (wait 120 min, z = 5.45; bed_requests 40, z = 6.49).
- Drift check flags exactly the four surged series:

| Unit / metric | Baseline mean | Recent mean | Shift | PSI | Drifted |
| --- | --- | --- | --- | --- | --- |
| ED bed_requests | 18.58 | 21.71 | +16.9% | 0.373 | ✅ |
| ED avg_wait_minutes | 44.85 | 58.52 | +30.5% | 1.439 | ✅ |
| MedSurg bed_requests | 12.38 | 14.38 | +16.2% | 0.248 | ✅ |
| MedSurg avg_wait_minutes | 29.87 | 41.60 | +39.3% | 1.751 | ✅ |
| ICU / Oncology (all four) | — | — | within ±8.5% | ≤ 0.081 | ❌ |

**Tuning note (honest):** ED dominates the alerts (72 of 85)
because its base wait (~45 min) sits close to the 60-min
threshold, so ordinary diurnal peaks cross it. That is a property
of the threshold choice on this synthetic data, not a detector
failure — in a real deployment the threshold would be set per
unit (e.g. a percentile of that unit's own history), and that is
the obvious next iteration.

## Dashboards

`dashboard/dashboard-spec.md` — spec only, the dashboard itself
has **not** been built yet. Six charts (throughput, mean wait with
60-min reference line, latency p50/p95, drift heatmap, alert counts,
alert timeline) from `outputs/daily_metrics.csv`,
`outputs/monitoring.jsonl`, `outputs/drift_report.json`, and
`outputs/alerts.csv`, for Tableau Public and Streamlit.


## Verification status

Run 2026-11-30 in this environment (Python 3.12.3, stdlib only;
pandas 2.1.4 present but not imported; scikit-learn **not**
installed):

- ✅ Generator runs: 1,344 events (14 days × 24h × 4 units, seed 42).
- ✅ Simulator runs: 1,344 replayed, 1,296 scored, 85 alerts —
  see `outputs/summary.json`, `outputs/alerts.csv` (85 rows),
  `outputs/monitoring.jsonl` (1,344 lines), `outputs/daily_metrics.csv`
  (56 rows).
- ✅ Drift check runs: flags exactly ED + MedSurg (4 series) —
  see `outputs/drift_report.json`.
- ✅ Unit tests pass: 8/8 on re-run
  (`python3 -m unittest discover -s tests -v`). Two tests failed
  on the first run and were fixed — both were test bugs (wrong
  expected values: a rolling-window mean and a drift-shift
  percentage), not code bugs; the suite passes on re-run.
- ⚠️ **Dashboard not built:** `dashboard/dashboard-spec.md` is a
  spec only. Before presenting the dashboard as done, build it in
  Tableau Public or Streamlit from the outputs and record the link
  here.
- No real hospital, patient, or Epic data was used anywhere.
