# Airflow run evidence (local, synthetic)

All runs below were executed locally on 2026-12-15 (America/Los_Angeles;
log timestamps are UTC, 2026-12-16) with **Apache Airflow 2.10.5** on
Python 3.12.3, in a venv outside the project folder, SequentialExecutor
with a SQLite metadata DB (`AIRFLOW_HOME` also outside the project).
This is local execution evidence for a synthetic portfolio project —
not production Airflow cluster experience.

Environment used for every command:

```bash
export AIRFLOW_HOME=<outside-project>/airflow-home
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export PATH="<venv>/bin:$PATH"   # SequentialExecutor shells out to `airflow`
airflow db migrate               # SQLite metadata DB initialised
airflow dags list                # streaming_lakehouse_daily loads, owner mia-chiu
```

Raw logs are in `docs/logs/`.

## 1. Full DAG run with a retry (logical date 2026-12-15)

Command (flaky-source demo switch makes the first task fail once):

```bash
LAKEHOUSE_DEMO_FLAKY_SOURCE=1 airflow dags test streaming_lakehouse_daily 2026-12-15
# exit code 0, wall time 48.7s (includes the retry delay)
```

Log: `docs/logs/main_run_2026-12-15.log`. Key lines:

```
06:11:52 UTC  Marking task as UP_FOR_RETRY  task_id=check_source_ready
              RuntimeError: Simulated transient source outage (demo switch ...)
06:12:35 UTC  Marking task as SUCCESS       task_id=check_source_ready   (retry)
06:12:35 UTC  Marking task as SUCCESS       task_id=generate_bronze_events
06:12:36 UTC  Marking task as SUCCESS       task_id=process_microbatches
06:12:36 UTC  Marking task as SUCCESS       task_id=build_gold_aggregates
06:12:37 UTC  Marking task as SUCCESS       task_id=run_data_quality_checks
06:12:37 UTC  Marking task as SUCCESS       task_id=publish_run_summary
              DagRun Finished ... state=success
```

Result (`outputs/airflow/2026-12-15/run_summary.json`): 965 events in
log (900 generated + 45 duplicates + 20 late), batch stats
`read=965, duplicates_skipped=45, late_applied=230, upserted=690`,
287 silver orders, checkpoints `{0: 312, 1: 345, 2: 305}`, gold by
status created 61 / paid 80 / refunded 76 / shipped 70 orders
(reconciles to 287), all 4 DQ checks passed.

## 2. Backfill (logical dates 2026-12-12 → 2026-12-14)

```bash
airflow dags backfill --reset-dagruns -y -s 2026-12-12 -e 2026-12-14 streaming_lakehouse_daily
# exit code 0, wall time 88.8s
```

Log: `docs/logs/backfill_2026-12-12_2026-12-14.log` — 3 DagRuns,
`execution_date=2026-12-12/13/14`, each `state=success`.

| Logical date | Events | Silver orders | Duplicates skipped | Late applied | DQ |
|---|---|---|---|---|---|
| 2026-12-12 | 965 | 282 | 45 | 215 | passed |
| 2026-12-13 | 965 | 286 | 45 | 230 | passed |
| 2026-12-14 | 965 | 287 | 45 | 230 | passed |
| 2026-12-15 | 965 | 287 | 45 | 230 | passed |

Each date wrote only its own partition
(`outputs/airflow/<date>/…`), and each gold order total reconciles to
that date's silver count.

## 3. Idempotent re-run (logical date 2026-12-15 again)

```bash
sha256sum outputs/airflow/2026-12-15/gold_summary.json outputs/airflow/2026-12-15/run_summary.json
airflow dags test streaming_lakehouse_daily 2026-12-15   # exit 0, 6.0s, 6/6 tasks SUCCESS
sha256sum -c before.sha                                  # both files: OK
```

Hashes before and after the re-run, identical:

```
addee056eddb5b71c54b38c12698a698667a5c58170713fda7b14ae1b398b467  gold_summary.json
a5cd42dbff34888a41f8253f007b2581f4f063ef01c556187969c68e8e76d383  run_summary.json
```

Log: `docs/logs/rerun_2026-12-15_idempotency.log`.

## 4. Data-quality gate blocks bad data (logical date 2026-12-10)

```bash
LAKEHOUSE_DEMO_BAD_DATA=1 airflow dags test streaming_lakehouse_daily 2026-12-10
# exit code 1, wall time 138.1s (DQ task retried twice before failing)
```

Log: `docs/logs/dq_failure_2026-12-10.log`. The demo switch corrupts
one silver amount to a negative value; then:

```
ValueError: Data quality checks failed for 2026-12-10: ['positive_amounts'] (...)
06:14:44 UTC  Marking task as UP_FOR_RETRY  task_id=run_data_quality_checks
06:15:37 UTC  Marking task as UP_FOR_RETRY  task_id=run_data_quality_checks
06:16:57 UTC  Marking task as FAILED        task_id=run_data_quality_checks
              DagRun Finished ... state=failed
```

No `run_summary.json` was published for 2026-12-10 — bad data stops
the pipeline instead of reaching gold consumers.

## 5. Tests

```bash
python -m unittest discover -s tests -v   # in the Airflow venv
# Ran 14 tests in 0.678s — OK
```

14/14 passed: 6 original pipeline tests (determinism, duplicates/late
events, idempotent merge, latest-event-wins, gold/DQ, checkpoint
resume), 5 date-partitioned task tests (full-day run, idempotent
re-run, independent partitions, DQ blocks bad data, flaky source
recovers), 3 DAG tests (imports without errors, 6-task chain and
dependencies, retries=2 and catchup=False). Log: `docs/logs/tests.log`.
With system Python (no Airflow) the 3 DAG tests skip and the other
11 pass.
