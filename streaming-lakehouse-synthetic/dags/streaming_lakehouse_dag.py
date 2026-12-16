"""Daily streaming-lakehouse pipeline, orchestrated by Apache Airflow.

Synthetic / portfolio project, executed locally with Airflow 2.10.5
(SequentialExecutor + SQLite metadata DB — see README for what a
production deployment would change). This is local execution
evidence, not production Airflow cluster experience.

One DAG run processes one logical date end to end:

    check_source_ready
        -> generate_bronze_events      (ingest the day's event log)
        -> process_microbatches        (idempotent merge into silver)
        -> build_gold_aggregates       (gold summary by status)
        -> run_data_quality_checks     (fails the run on bad data)
        -> publish_run_summary

Re-running a logical date is safe: events are seeded by date and
silver is rebuilt with an idempotent merge, so retries, manual
re-runs, and backfills converge to identical gold output instead of
double-counting. ``catchup=False`` means the scheduler will not
create runs for every day since ``start_date`` when the DAG is first
unpaused; historical dates are loaded explicitly with
``airflow dags backfill``.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

from airflow import DAG
from airflow.operators.python import PythonOperator

# Make the project's src/ importable wherever Airflow loads this file.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from lakehouse_tasks import (  # noqa: E402
    build_gold_aggregates,
    check_source_ready,
    generate_bronze_events,
    process_microbatches,
    publish_run_summary,
    run_data_quality_checks,
)

default_args = {
    "owner": "mia-chiu",
    "retries": 2,
    # Short delay so the local retry demo finishes quickly; a
    # production pipeline would use minutes with backoff.
    "retry_delay": timedelta(seconds=30),
    "retry_exponential_backoff": True,
    "depends_on_past": False,
}

with DAG(
    dag_id="streaming_lakehouse_daily",
    description=(
        "Synthetic streaming lakehouse: daily event log -> micro-batch "
        "idempotent merge -> gold aggregates -> DQ checks."
    ),
    start_date=datetime(2026, 12, 1),
    schedule="@daily",
    catchup=False,
    max_active_runs=1,
    default_args=default_args,
    tags=["synthetic", "portfolio", "lakehouse"],
    doc_md=__doc__,
) as dag:
    # Each callable receives the logical date via op_kwargs templating,
    # so backfills process the historical date, not "today".
    check_source = PythonOperator(
        task_id="check_source_ready",
        python_callable=check_source_ready,
        op_kwargs={"ds": "{{ ds }}"},
    )
    generate_bronze = PythonOperator(
        task_id="generate_bronze_events",
        python_callable=generate_bronze_events,
        op_kwargs={"ds": "{{ ds }}"},
    )
    process = PythonOperator(
        task_id="process_microbatches",
        python_callable=process_microbatches,
        op_kwargs={"ds": "{{ ds }}"},
    )
    build_gold = PythonOperator(
        task_id="build_gold_aggregates",
        python_callable=build_gold_aggregates,
        op_kwargs={"ds": "{{ ds }}"},
    )
    dq = PythonOperator(
        task_id="run_data_quality_checks",
        python_callable=run_data_quality_checks,
        op_kwargs={"ds": "{{ ds }}"},
    )
    publish = PythonOperator(
        task_id="publish_run_summary",
        python_callable=publish_run_summary,
        op_kwargs={"ds": "{{ ds }}"},
    )

    check_source >> generate_bronze >> process >> build_gold >> dq >> publish
