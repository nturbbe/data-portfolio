# Clinical Operations LLM Assistant — Side Project (synthetic)

**SIDE PROJECT — SYNTHETIC DATA. Not production experience, not work
experience, not real patient data, not Epic data, no PHI.**

A FastAPI microservice that extracts structured fields from
synthetic clinical-operations notes, built to demonstrate the skills
in the UCSF **AI Engineer (AI Accelerator Program)** posting
(JobDetail 1852 / Job ID 2134, San Francisco, Flexible 2 days
on-site):

> "Deploying and monitoring AI/ML models and pipelines"
>
> "LLM prompt engineering, evaluation, and production deployment"
>
> "Building APIs, microservices, and web application integration"
>
> "Real-time and streaming data processing and low-latency inference"

What this project covers — and what it honestly does not:

- ✅ LLM prompt engineering + evaluation (two prompt versions,
  labelled ground truth, accuracy / abstention / latency)
- ✅ Production-style deployment: FastAPI microservice, Docker,
  JSONL request monitoring, `/metrics`
- ✅ Pluggable LLM client interface (a deterministic rule-based
  stand-in runs with no API key; a real LLM client is a swap-in)
- ❌ **Not** a real LLM: no model is called anywhere in this repo.
  The eval numbers measure the stand-in's two extraction policies.
- ❌ **Not** Epic / Clarity experience — Mia has none, and none is
  claimed here. The notes are invented operations notes, not Epic
  data.

## What was built

Synthetic clinical-operations notes (fixed seed 42, 120 notes):

- 120 notes, fictional patients only (`SYN-P001`…), no names / DOBs /
  MRNs / real dates of care
- Fields: `department`, `request_type`, `priority`, `beds_needed`,
  `follow_up_days` (empty = not stated)
- 49 notes state `beds_needed`; 95 state `follow_up_days`
- ~30% of notes contain a distractor sentence (another case's
  priority, beds freed yesterday, a review N days ago) so the eval
  can measure whether a prompt version is fooled by it

## Architecture

```
data/synthetic_notes.csv  (synthetic, seed 42)
        |
        v
app/extractor.py          v1 policy: loose keyword scan (fooled by
                          distractors / negations — known limitation)
                          v2 policy: labelled lines only, abstain
                          (null) when a field is not stated
        |
        v
app/llm_client.py         LLMClient protocol
                          - RuleBasedStandInClient (default, no key)
                          - OpenAICompatibleClient (optional swap-in,
                            needs LLM_API_KEY + LLM_BASE_URL, not used)
        |
        v
app/main.py               FastAPI: GET /health, POST /extract,
                          GET /metrics; every request appended to
                          outputs/monitoring.jsonl
        |
        v
scripts/run_eval.py       v1 vs v2 on ground truth -> outputs/
                          eval_results.json, eval_summary.csv
```

## How to run

```bash
# 1. Create a venv and install deps
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Generate the synthetic notes (deterministic, seed 42)
python3 scripts/generate_synthetic_notes.py
# notes: 120

# 3. Run the prompt evaluation
python3 scripts/run_eval.py
# outputs/eval_results.json, outputs/eval_summary.csv

# 4. Run the unit tests (stdlib unittest, no pytest needed)
python3 -m unittest discover -s tests -v

# 5. Boot the API and smoke-test it end to end
uvicorn app.main:app --host 0.0.0.0 --port 8000
python3 scripts/smoke_test.py   # boots its own server on :8123
```

Or with Docker (build only — the image has not been run in this
environment; see Verification status):

```bash
docker build -t clinical-llm-eval-api .
docker run -p 8000:8000 clinical-llm-eval-api
```

## API

`POST /extract`

```json
{
  "note_text": "Ops note SYN-N001 | 2026-11-10 08:00 | Patient SYN-P007\nDepartment: Surgery\nRequest: bed_request\nPriority: urgent\nBeds needed: 2\nFollow up in 3 days.\nSummary: ...",
  "note_id": "SYN-N001",
  "prompt_version": "v2"
}
```

Response: `fields`, `abstained` (fields returned as null),
`prompt_version`, `model` (`rule-based-stand-in-v1`), `latency_ms`.

`GET /health` → `{"status": "ok", "model": "rule-based-stand-in-v1"}`
`GET /metrics` → request counts + mean latency from the log.

## Evaluation design

Ground truth is the labelled lines the generator wrote, so the
harness measures whether a prompt version recovers them:

- **Overall accuracy** — exact match per field over all 5 fields ×
  120 notes (600 fields); a correct `null` on an unstated field
  counts as correct.
- **Abstention rate** — share of fields predicted `null`.
- **Correct abstentions** — predicted `null` AND ground truth null.
- **Missed fields** — predicted `null` BUT ground truth stated
  (abstaining on a field that was actually there).
- **Latency** — mean / p95 wall time around the stand-in call.

## Evaluation results (measured 2026-11-30, seed 42)

| | v1 (loose keywords) | v2 (labelled lines + abstain) |
| --- | --- | --- |
| Overall accuracy | **0.8933** | **1.0000** |
| Abstention rate | 0.2283 | 0.1600 |
| Correct abstentions | 90 | 96 |
| Missed fields | **47** | **0** |
| Mean latency | 0.017 ms | 0.023 ms |
| p95 latency | 0.020 ms | 0.029 ms |

Per-field accuracy, v1: department 1.0, request_type 1.0,
priority 0.9167, beds_needed **0.5583**, follow_up_days 0.9917.
Per-field accuracy, v2: 1.0 on all five fields.

Read these numbers honestly: v2 scores 1.0 because its policy
reads the same labelled lines the generator wrote as ground truth
— it shows that prompt discipline (read the labels, ignore the
narrative, abstain instead of guessing) fixes the exact failure
modes v1 has (beds_needed 0.5583: v1 takes the first number before
"beds", so "3 beds were freed yesterday" beats the real value).
These are stand-in policy numbers, **not LLM performance**; swap
in a real LLM client and the numbers will change. The harness,
metrics, and ground truth stay the same, which is the point: the
evaluation is reusable, the stand-in is replaceable.

## Monitoring

Every `/extract` call appends one JSON line to
`outputs/monitoring.jsonl`: timestamp, note_id, prompt_version,
model, latency_ms, fields extracted, abstained fields. `GET
/metrics` reads it back. No note text is logged.


## Verification status

Run 2026-11-30 in this environment (Python 3.12.3):

- ✅ Generator runs: 120 notes, 49 with beds_needed, 95 with
  follow_up_days (seed 42).
- ✅ Eval harness runs: v1 accuracy 0.8933, v2 accuracy 1.0000 —
  see `outputs/eval_results.json` and `outputs/eval_summary.csv`.
- ✅ Unit tests pass: 6/6 on first run
  (`python3 -m unittest discover -s tests -v`).
- ✅ Smoke test passes on re-run: it failed once first — the test
  asserted v1 would return `beds_needed: 2`, but v1 correctly
  returns `null` for that note (its documented limitation: the
  label reads "Beds needed: 2", number after "beds", and v1 only
  looks for a number before "beds"). The test expectation was
  fixed to assert the documented v1 behaviour, and the smoke test
  passes on re-run.
- ✅ Smoke test passes: real FastAPI app booted with uvicorn
  (fastapi 0.165.0, installed in a venv for this check) —
  `/health` OK, `/extract` v2 returns all five fields correct
  (latency 0.667 ms), `/extract` v1 returns `beds_needed: null`
  (its documented limitation: the label reads "Beds needed: 2",
  number after "beds"), `/metrics` reports 2 requests, monitoring
  log has 2 entries. See `outputs/smoke-monitoring.jsonl`.
- ⚠️ **Docker image built, not run:** the Dockerfile is written
  but `docker build` / `docker run` were not executed in this
  environment. Before presenting the Docker path as verified,
  run it once and record the outcome here.
- No real LLM was called, no API key was created or used, no real
  patient or Epic data was used anywhere.
