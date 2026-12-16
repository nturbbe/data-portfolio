# Streaming Lakehouse Pipeline — Airflow-Orchestrated (Synthetic / Portfolio)

**Synthetic data, portfolio project — not production experience.** This project demonstrates, with runnable local code, the patterns behind Kafka → Spark Structured Streaming → Delta Lake stacks, orchestrated by a real Apache Airflow DAG that was actually executed locally (Airflow 2.10.5, Python 3.12.3, SequentialExecutor + SQLite metadata DB). No Kafka broker, Spark cluster, Databricks workspace, cloud account, or production Airflow cluster was used; the event log and tables are local JSON so anyone can run and test it. Execution evidence (commands, task states, retry/backfill/DQ-failure logs) is in [`docs/run_evidence.md`](docs/run_evidence.md).

## What it demonstrates
- Partitioned append-only event log (3 partitions, per-partition offsets), at-least-once delivery with ~5% duplicate events and late-arriving events (deterministic per-date seed).
- Micro-batch consumption with checkpointed offsets.
- Idempotent upsert/merge into a silver table: dedupe by `event_id`, latest `event_time` wins per order, late events recorded without overwriting newer state — replaying a batch changes nothing (exactly-once effect).
- Gold aggregates by order status plus data-quality checks (null keys, positive amounts, valid statuses, gold/silver count reconciliation) that fail the DAG run when violated.
- Airflow orchestration of one logical date end to end, with retries, backfill over historical dates, and idempotent re-runs (verified byte-identical gold output).

## Architecture

```
                 Apache Airflow 2.10.5 (local, SequentialExecutor)
                 DAG: streaming_lakehouse_daily  (@daily, catchup=False)
  ┌──────────────────┐   ┌──────────────────────┐   ┌────────────────────┐
  │ check_source_    │──▶│ generate_bronze_     │──▶│ process_           │
  │ ready            │   │ events               │   │ microbatches       │
  │ (source sensor   │   │ (ingest: 965 events  │   │ (checkpointed      │
  │  stand-in)       │   │  -> bronze JSON)     │   │  idempotent merge  │
  └──────────────────┘   └──────────────────────┘   │  -> silver JSON)   │
                                                    └─────────┬──────────┘
  ┌──────────────────┐   ┌──────────────────────┐             ▼
  │ publish_run_     │◀──│ run_data_quality_    │   ┌────────────────────┐
  │ summary          │   │ checks               │◀──│ build_gold_        │
  │ (deterministic   │   │ (raises -> DAG run   │   │ aggregates         │
  │  run_summary)    │   │  fails on bad data)  │   │ (gold by status)   │
  └──────────────────┘   └──────────────────────┘   └────────────────────┘

  outputs/airflow/<logical-date>/  bronze_events.json
                                   silver_orders.json
                                   gold_summary.json
                                   run_summary.json
```

Each task receives the logical date via `op_kwargs={"ds": "{{ ds }}"}` and reads/writes only that date's partition directory, so a backfill processes the historical date — not "today".

| Task | What it does |
|---|---|
| `check_source_ready` | Fail-fast upstream check (production: a sensor / landing-zone availability check). |
| `generate_bronze_events` | Writes the day's raw event log: 900 generated events + 45 duplicates + 20 late arrivals = 965 events, seed derived from the date. |
| `process_microbatches` | Consumes bronze in batches of 200, idempotent merge into silver, records per-partition checkpoint offsets. |
| `build_gold_aggregates` | Aggregates silver orders/revenue by status. |
| `run_data_quality_checks` | 4 DQ checks; raises `ValueError` so the task and DAG run fail if any check fails. |
| `publish_run_summary` | Writes the deterministic per-date summary (no timestamps, so idempotent re-runs are byte-identical). |

DAG settings: `schedule="@daily"`, `start_date=2026-12-01`, `catchup=False`, `max_active_runs=1`, `retries=2`, `retry_delay=30s` with exponential backoff (shortened for the local demo; production would use minutes), `depends_on_past=False`, owner `mia-chiu`, tags `synthetic/portfolio/lakehouse`.

## Run it

### Pipeline only (no Airflow, standard library only)
```bash
python3 src/pipeline.py          # writes outputs/bronze_events.json, checkpoint.json, gold_summary.json
python3 -m unittest discover -s tests -v   # DAG tests skip if Airflow is absent
```

### With Airflow (actually executed for this project)
```bash
# 1. Create a venv OUTSIDE the project folder and install pinned Airflow
python3 -m venv ~/.venvs/airflow-portfolio
source ~/.venvs/airflow-portfolio/bin/activate
pip install -r requirements-airflow.txt \
  --constraint https://raw.githubusercontent.com/apache/airflow/constraints-2.10.5/constraints-3.12.txt

# 2. Point Airflow at this project's DAGs; keep AIRFLOW_HOME outside the repo
export AIRFLOW_HOME=~/.airflow-portfolio
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export PATH="$VIRTUAL_ENV/bin:$PATH"   # SequentialExecutor shells out to `airflow`

# 3. Initialise the metadata DB and verify the DAG loads
airflow db migrate
airflow dags list

# 4. Run one logical date end to end
airflow dags test streaming_lakehouse_daily 2026-12-15

# 5. Backfill historical dates
airflow dags backfill --reset-dagruns -y -s 2026-12-12 -e 2026-12-14 streaming_lakehouse_daily

# 6. Tests (14 tests, including DAG structure)
python -m unittest discover -s tests -v
```

Demo switches (default off; used only for the evidence runs):
- `LAKEHOUSE_DEMO_FLAKY_SOURCE=1 airflow dags test streaming_lakehouse_daily 2026-12-15` — `check_source_ready` fails its first attempt, Airflow marks it `UP_FOR_RETRY`, waits out the retry delay, and the retry succeeds. Delete `outputs/airflow/_demo_flaky_marker_2026-12-15` to demo again.
- `LAKEHOUSE_DEMO_BAD_DATA=1 airflow dags test streaming_lakehouse_daily 2026-12-10` — one silver amount is corrupted to negative, the DQ task raises, retries are exhausted, and the DAG run fails instead of publishing bad gold data.

## Retry, backfill, and idempotency — how they are proven
Full logs and numbers: [`docs/run_evidence.md`](docs/run_evidence.md). Summary of the 2026-12-15 local runs:
- **Full run + retry:** `airflow dags test … 2026-12-15` with the flaky-source switch: `check_source_ready` → `UP_FOR_RETRY` at 06:11:52 UTC, retry `SUCCESS` at 06:12:35 UTC, remaining 5 tasks `SUCCESS`, DagRun `state=success`. 965 events → 287 silver orders, all DQ checks passed.
- **Backfill:** `airflow dags backfill -s 2026-12-12 -e 2026-12-14` → 3 DagRuns, all `state=success` (282 / 286 / 287 silver orders, DQ passed each day, gold order counts reconcile to silver).
- **Idempotent re-run:** re-running 2026-12-15 produced byte-identical `gold_summary.json` and `run_summary.json` (SHA-256 verified before/after). Events are seeded by logical date and silver is rebuilt with the idempotent merge, so a retry/backfill converges instead of double-counting.
- **DQ gate:** the bad-data run for 2026-12-10 failed at `run_data_quality_checks` (`positive_amounts` check) and never published a run summary.

## How this maps to production (honest framing)
| This project (executed locally) | Production equivalent (not claimed) |
|---|---|
| JSON partitioned log + offsets | Kafka topics/partitions |
| Python micro-batch + checkpoint offsets | Spark Structured Streaming + checkpoint location |
| Dict upsert/merge, date-partition overwrite | Delta Lake / Iceberg `MERGE INTO`, partition overwrite |
| DQ check task raising on failure | dbt tests / Great Expectations as an Airflow task |
| Airflow SequentialExecutor + SQLite, one machine | CeleryExecutor/KubernetesExecutor, Postgres metadata DB, scheduler/webserver/workers, secrets backend, remote log storage — **none of these were used** |
| `check_source_ready` Python check | Airflow sensors / dataset-aware scheduling |
| Local JSON partitions | S3/GCS bronze/silver/gold (see design-only `terraform/main.tf`, not applied) |

What transfers: DAG design, task decomposition, logical-date handling, retry/backfill/idempotency semantics, and DQ gating. What does not: operating an Airflow cluster, executor scaling, or production incident experience.
