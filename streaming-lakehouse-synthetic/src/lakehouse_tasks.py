"""Date-partitioned task functions orchestrated by the Airflow DAG.

Synthetic / portfolio project. Each function handles exactly one
logical date (``ds``, ``YYYY-MM-DD``) and writes only inside that
date's partition directory::

    outputs/airflow/<ds>/bronze_events.json
    outputs/airflow/<ds>/silver_orders.json
    outputs/airflow/<ds>/gold_summary.json
    outputs/airflow/<ds>/run_summary.json

Idempotency contract: the events for a date are generated from a
seed derived from the date, and silver is rebuilt deterministically
from that date's bronze log with the idempotent merge in
``pipeline.merge_silver``. Re-running the same logical date (retry,
manual re-run, or backfill) therefore produces byte-identical gold
output instead of double-counting. In production the same contract
is usually implemented as "overwrite/merge one date partition"
(Delta/Iceberg ``MERGE`` or partition overwrite); here the partition
is a local JSON directory so it runs anywhere.

Demo switches (both default off, used only to produce the run
evidence in ``docs/run_evidence.md``):

- ``LAKEHOUSE_DEMO_FLAKY_SOURCE=1`` — ``check_source_ready`` raises
  on its first attempt for a date, then succeeds on Airflow retry.
- ``LAKEHOUSE_DEMO_BAD_DATA=1`` — ``process_microbatches`` corrupts
  one silver amount to a negative value so the DQ task must fail
  the DAG run.
"""
from __future__ import annotations

import json
import os
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from pipeline import PARTITIONS, dq_checks, generate_events, gold_aggregates, merge_silver

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_ROOT = PROJECT_ROOT / "outputs" / "airflow"
BATCH_SIZE = 200
EVENTS_PER_DAY = 900


def output_root() -> Path:
    """Root for date partitions; overridable for tests/backfills."""
    return Path(os.environ.get("LAKEHOUSE_OUTPUT_ROOT", DEFAULT_OUTPUT_ROOT))


def partition_dir(ds: str) -> Path:
    path = output_root() / ds
    path.mkdir(parents=True, exist_ok=True)
    return path


def seed_for_date(ds: str) -> int:
    """Deterministic per-date seed: same date, same events, every run."""
    return int(ds.replace("-", "")) % 100_000


def _write_json(path: Path, payload) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True))


def _read_json(path: Path):
    return json.loads(path.read_text())


def check_source_ready(ds: str) -> dict:
    """Fail fast if the upstream source is not ready for ``ds``.

    In production this is where a sensor / file-availability /
    row-count check on the landing zone would live. Locally the
    synthetic source is always ready, unless the flaky-demo switch
    is on, in which case the first attempt raises a transient error
    so Airflow's retry behaviour can be observed in the logs.
    """
    if os.environ.get("LAKEHOUSE_DEMO_FLAKY_SOURCE") == "1":
        marker = output_root() / f"_demo_flaky_marker_{ds}"
        marker.parent.mkdir(parents=True, exist_ok=True)
        if not marker.exists():
            marker.write_text("first attempt failed on purpose (demo)\n")
            raise RuntimeError(
                "Simulated transient source outage (demo switch "
                "LAKEHOUSE_DEMO_FLAKY_SOURCE=1); Airflow should retry."
            )
    return {"ds": ds, "source_ready": True}


def generate_bronze_events(ds: str) -> dict:
    """Ingest step: write the day's raw event log (bronze)."""
    midnight = datetime.strptime(ds, "%Y-%m-%d").replace(tzinfo=timezone.utc)
    events = generate_events(
        n=EVENTS_PER_DAY,
        seed=seed_for_date(ds),
        base_time=int(midnight.timestamp()),
    )
    path = partition_dir(ds) / "bronze_events.json"
    _write_json(path, events)
    return {"ds": ds, "events_in_log": len(events), "bronze_path": str(path)}


def process_microbatches(ds: str) -> dict:
    """Consume bronze in micro-batches; idempotent merge into silver."""
    part = partition_dir(ds)
    events = _read_json(part / "bronze_events.json")
    events.sort(key=lambda e: (e["partition"], e["offset"]))

    silver = {"orders": {}, "_seen_event_ids": set()}
    totals = defaultdict(int)
    checkpoints = {}
    for i in range(0, len(events), BATCH_SIZE):
        batch = events[i : i + BATCH_SIZE]
        for key, value in merge_silver(silver, batch).items():
            totals[key] += value
        for partition in range(PARTITIONS):
            offsets = [e["offset"] for e in batch if e["partition"] == partition]
            if offsets:
                checkpoints[str(partition)] = max(offsets)

    orders = {str(order_id): order for order_id, order in silver["orders"].items()}
    if os.environ.get("LAKEHOUSE_DEMO_BAD_DATA") == "1" and orders:
        # Demo only: corrupt one amount so the DQ task must block.
        first = next(iter(orders.values()))
        first["amount"] = -abs(first["amount"])

    _write_json(
        part / "silver_orders.json",
        {
            "ds": ds,
            "orders": orders,
            "seen_event_ids": sorted(silver["_seen_event_ids"]),
            "checkpoints": checkpoints,
            "batch_stats": dict(totals),
        },
    )
    return {
        "ds": ds,
        "silver_orders": len(orders),
        "batch_stats": dict(totals),
        "checkpoints": checkpoints,
    }


def _load_silver(ds: str) -> dict:
    raw = _read_json(partition_dir(ds) / "silver_orders.json")
    return {
        "orders": {int(order_id): order for order_id, order in raw["orders"].items()},
        "_seen_event_ids": set(raw["seen_event_ids"]),
    }


def build_gold_aggregates(ds: str) -> dict:
    """Aggregate silver into the gold summary for the date."""
    silver = _load_silver(ds)
    gold = gold_aggregates(silver)
    _write_json(partition_dir(ds) / "gold_summary.json", {"ds": ds, "gold_by_status": gold})
    return {"ds": ds, "gold_by_status": gold}


def run_data_quality_checks(ds: str) -> dict:
    """Run DQ checks; raise (fail the task/DAG) if any check fails."""
    silver = _load_silver(ds)
    gold = _read_json(partition_dir(ds) / "gold_summary.json")["gold_by_status"]
    checks = dq_checks(silver, gold)
    if not all(checks.values()):
        failed = [name for name, ok in checks.items() if not ok]
        raise ValueError(f"Data quality checks failed for {ds}: {failed} ({checks})")
    return {"ds": ds, "dq_checks": checks, "dq_passed": True}


def publish_run_summary(ds: str) -> dict:
    """Write the deterministic per-date run summary (no timestamps,
    so an idempotent re-run produces an identical file)."""
    part = partition_dir(ds)
    bronze = _read_json(part / "bronze_events.json")
    silver_raw = _read_json(part / "silver_orders.json")
    gold = _read_json(part / "gold_summary.json")["gold_by_status"]
    silver = _load_silver(ds)
    checks = dq_checks(silver, gold)
    summary = {
        "synthetic": True,
        "ds": ds,
        "seed": seed_for_date(ds),
        "events_in_log": len(bronze),
        "silver_orders": len(silver_raw["orders"]),
        "batch_stats": silver_raw["batch_stats"],
        "checkpoints": silver_raw["checkpoints"],
        "gold_by_status": gold,
        "dq_checks": checks,
        "dq_passed": all(checks.values()),
    }
    _write_json(part / "run_summary.json", summary)
    return summary
