# UCSF AI Engineer — Side Projects (synthetic)

**SIDE PROJECTS — PORTFOLIO / IN PROGRESS ONLY. Synthetic data
throughout. Not production experience, not work experience.**

Built for the UCSF **AI Engineer (AI Accelerator Program)** posting
(JobDetail 1852 / Job ID 2134, San Francisco, Flexible 2 days
on-site). These projects sit alongside — and do **not** modify or
replace — Mia's existing Discord project
(`../discord-gaming-analytics/`), which stays exactly as it was.

## Honest framing

- Mia has **4+ years** of data/AI experience (DTSC Data Engineer,
  Nov 2023–present; UC Irvine; NSF Fellow). The UCSF posting asks
  for **5+ years** of AI/ML applications. These projects demonstrate
  the *skills* in the posting; they do **not** claim 5 years of
  experience, and must never be presented as doing so.
- Mia's **real** experience belongs on the resume, not here: her
  production LLM/OCR work at DTSC (~100 documents/day) and her NSF
  time-series neural modelling are real work experience. These two
  projects are portfolio work only.
- Mia has **no** Epic / Clarity experience, and none is claimed in
  either project. Both use invented data only — no real patient
  data, no Epic data, no PHI.

## The two projects

| Project | What it demonstrates (mapped to the posting) |
| --- | --- |
| [`clinical-llm-eval-api/`](./clinical-llm-eval-api/) — Clinical Operations LLM Assistant (synthetic) | LLM prompt engineering + evaluation (v1 vs v2, accuracy / abstention / latency); deploying/monitoring AI models and pipelines (FastAPI microservice, JSONL monitoring, `/metrics`); APIs/microservices (pluggable LLM client, no key needed) |
| [`streaming-ml-monitoring/`](./streaming-ml-monitoring/) — Real-time Operations Signal Monitor (synthetic) | Real-time/streaming data + low-latency inference (1,344 events replayed, mean processing latency 0.11 ms); deploying/monitoring AI/ML pipelines (rolling-baseline z-score scorer, alert thresholds, drift check with mean shift + PSI); web-app integration (Tableau / Streamlit dashboard spec) |

## Results at a glance (measured 2026-11-30, seed 42)

- **Clinical LLM eval:** v1 accuracy 0.8933 (beds_needed 0.5583 —
  fooled by distractors) vs v2 accuracy 1.0000 with 0 missed fields.
  Stand-in policy numbers, not LLM performance — see that
  project's README for the honest reading.
- **Streaming monitor:** 1,344 events, 85 alerts, designed day-8 ED
  spike caught (z = 5.45 / 6.49), drift check flags exactly the four
  surged ED + MedSurg series.

## Verification status

- ✅ Both generators run (120 synthetic notes; 1,344 stream events).
- ✅ Both eval/monitor runs complete with outputs committed under
  each project's `outputs/`.
- ✅ Unit tests pass: clinical 6/6, streaming 8/8 (stdlib unittest).
- ✅ FastAPI smoke test passes against the real app (uvicorn,
  fastapi 0.165.0 in a venv for the check).
- ⚠️ Docker image for `clinical-llm-eval-api` is written but not
  built/run here; the Tableau/Streamlit dashboard for
  `streaming-ml-monitoring` is a spec only, not built yet.
- No credentials were created and no paid API was called.

## Layout

```
ucsf-ai-engineer-projects/
├── README.md                  (this file)
├── clinical-llm-eval-api/
│   ├── README.md              (architecture, eval design, results)
│   ├── app/                   (extractor, llm_client, FastAPI main)
│   ├── scripts/               (generate, run_eval, smoke_test)
│   ├── tests/                 (unittest, 6 tests)
│   ├── data/                  (synthetic_notes.csv, seed 42)
│   ├── outputs/               (eval_results.json, eval_summary.csv)
│   ├── Dockerfile
│   └── portfolio-blurb.md
└── streaming-ml-monitoring/
    ├── README.md              (architecture, results, tuning note)
    ├── src/                   (model, monitoring, drift)
    ├── scripts/               (generate, simulator, drift_check)
    ├── tests/                 (unittest, 8 tests)
    ├── data/                  (stream_events.csv, seed 42)
    ├── outputs/               (monitoring.jsonl, alerts.csv,
    │                          summary.json, daily_metrics.csv,
    │                          drift_report.json)
    ├── dashboard/             (dashboard-spec.md)
    └── portfolio-blurb.md
```
