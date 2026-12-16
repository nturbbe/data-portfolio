"""Monitoring primitives: alert thresholds + JSONL logging.

Thresholds are explicit constants so an operator can see (and tune)
exactly what fires an alert. Nothing here pages anyone; alerts are
rows in ``outputs/alerts.csv`` and entries in the monitoring log.
"""
from __future__ import annotations

import json
from pathlib import Path

# Alert rules (synthetic operations signals):
WAIT_ALERT_MINUTES = 60.0   # average wait at/above 60 min -> alert
ZSCORE_ALERT = 3.0          # |z| >= 3 vs 24h rolling baseline -> alert


def check_alerts(unit: str, timestamp: str, metrics: dict, scores: dict) -> list[dict]:
    """Return alert dicts for one event (possibly empty)."""
    alerts: list[dict] = []
    wait = metrics.get("avg_wait_minutes")
    if wait is not None and wait >= WAIT_ALERT_MINUTES:
        alerts.append({
            "timestamp": timestamp, "unit": unit, "metric": "avg_wait_minutes",
            "value": wait, "rule": f"wait >= {WAIT_ALERT_MINUTES} min",
            "baseline_mean": scores.get("avg_wait_minutes", {}).get("mean"),
            "baseline_std": scores.get("avg_wait_minutes", {}).get("std"),
            "zscore": scores.get("avg_wait_minutes", {}).get("z"),
        })
    for metric in ("bed_requests", "avg_wait_minutes"):
        z = scores.get(metric, {}).get("z")
        if z is not None and abs(z) >= ZSCORE_ALERT:
            alerts.append({
                "timestamp": timestamp, "unit": unit, "metric": metric,
                "value": metrics.get(metric),
                "rule": f"|z| >= {ZSCORE_ALERT} vs 24h rolling baseline",
                "baseline_mean": scores.get(metric, {}).get("mean"),
                "baseline_std": scores.get(metric, {}).get("std"),
                "zscore": round(z, 2),
            })
    return alerts


def append_jsonl(path: str | Path, entry: dict) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(entry) + "\n")
