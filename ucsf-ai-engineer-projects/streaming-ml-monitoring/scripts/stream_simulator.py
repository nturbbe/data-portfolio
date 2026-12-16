#!/usr/bin/env python3
"""
Streaming simulation: replay synthetic events in timestamp order,
score each against its 24h rolling baseline, fire alerts, and log.

For every event it records real processing latency (perf_counter
around scoring — expect sub-millisecond; it is reported honestly,
not simulated). Warm-up: the first 12 events per unit/metric are
logged but not scored/alerted on (baseline too small).

Outputs (outputs/):
  monitoring.jsonl   one JSON object per event (metrics, z-scores,
                     alert flag, processing_latency_ms)
  alerts.csv         one row per fired alert
  summary.json       counts, alerts by unit/rule, latency stats
  daily_metrics.csv  per-day, per-unit aggregates (throughput, mean
                     wait, alert count) — the dashboard source

Usage:
    python3 scripts/stream_simulator.py [--events data/stream_events.csv]
"""
import argparse
import csv
import json
import os
import statistics
import sys
import time
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.model import RollingBaseline, score  # noqa: E402
from src.monitoring import append_jsonl, check_alerts  # noqa: E402

METRICS = ["bed_requests", "avg_wait_minutes"]


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(pct / 100 * len(ordered))))
    return ordered[idx]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", default="data/stream_events.csv")
    ap.add_argument("--outdir", default="outputs")
    args = ap.parse_args()

    with open(args.events, newline="") as f:
        events = sorted(csv.DictReader(f), key=lambda r: r["timestamp"])
    os.makedirs(args.outdir, exist_ok=True)
    log_path = os.path.join(args.outdir, "monitoring.jsonl")
    if os.path.exists(log_path):
        os.remove(log_path)

    baselines: dict[tuple[str, str], RollingBaseline] = {}
    alerts: list[dict] = []
    latencies: list[float] = []
    daily: dict[tuple[str, str], dict] = defaultdict(
        lambda: {"events": 0, "bed_requests": 0, "wait_sum": 0.0, "alerts": 0}
    )
    n_scored = 0

    for ev in events:
        unit, ts = ev["unit"], ev["timestamp"]
        metrics = {m: float(ev[m]) for m in METRICS}
        started = time.perf_counter()
        scores: dict[str, dict] = {}
        for m in METRICS:
            key = (unit, m)
            baseline = baselines.setdefault(key, RollingBaseline(window=24))
            scores[m] = score(metrics[m], baseline)
            baseline.add(metrics[m])
        fired = check_alerts(unit, ts, metrics, scores)
        latency_ms = (time.perf_counter() - started) * 1000
        latencies.append(latency_ms)
        if any(s["scored"] for s in scores.values()):
            n_scored += 1
        alerts.extend(fired)

        day = ts[:10]
        d = daily[(day, unit)]
        d["events"] += 1
        d["bed_requests"] += int(metrics["bed_requests"])
        d["wait_sum"] += metrics["avg_wait_minutes"]
        d["alerts"] += len(fired)

        append_jsonl(log_path, {
            "timestamp": ts, "unit": unit,
            "bed_requests": metrics["bed_requests"],
            "avg_wait_minutes": metrics["avg_wait_minutes"],
            "z_bed_requests": scores["bed_requests"]["z"],
            "z_avg_wait_minutes": scores["avg_wait_minutes"]["z"],
            "alert": bool(fired),
            "processing_latency_ms": round(latency_ms, 3),
        })

    with open(os.path.join(args.outdir, "alerts.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["timestamp", "unit", "metric", "value",
                                          "rule", "baseline_mean", "baseline_std",
                                          "zscore"])
        w.writeheader()
        w.writerows(alerts)

    with open(os.path.join(args.outdir, "daily_metrics.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date", "unit", "events", "bed_requests", "mean_wait_minutes",
                    "alerts"])
        for (day, unit) in sorted(daily):
            d = daily[(day, unit)]
            w.writerow([day, unit, d["events"], d["bed_requests"],
                        round(d["wait_sum"] / d["events"], 1), d["alerts"]])

    by_unit: dict[str, int] = defaultdict(int)
    by_rule: dict[str, int] = defaultdict(int)
    for a in alerts:
        by_unit[a["unit"]] += 1
        by_rule[a["rule"]] += 1
    summary = {
        "events_replayed": len(events),
        "events_scored": n_scored,
        "alerts_total": len(alerts),
        "alerts_by_unit": dict(sorted(by_unit.items())),
        "alerts_by_rule": dict(sorted(by_rule.items())),
        "mean_processing_latency_ms": round(statistics.fmean(latencies), 3),
        "p95_processing_latency_ms": round(_percentile(latencies, 95), 3),
        "max_processing_latency_ms": round(max(latencies), 3),
    }
    with open(os.path.join(args.outdir, "summary.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print(f"events replayed: {len(events)} (scored: {n_scored})")
    print(f"alerts total: {len(alerts)} by unit: {dict(sorted(by_unit.items()))}")
    print(f"alerts by rule: {dict(sorted(by_rule.items()))}")
    print(f"processing latency ms: mean={summary['mean_processing_latency_ms']} "
          f"p95={summary['p95_processing_latency_ms']} max={summary['max_processing_latency_ms']}")
    print(f"wrote {args.outdir}/monitoring.jsonl, alerts.csv, summary.json, daily_metrics.csv")


if __name__ == "__main__":
    main()
