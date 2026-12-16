#!/usr/bin/env python3
"""
Drift check: compare a baseline period (days 1-7) with a recent
period (days 12-14) for each unit and metric, using src/drift.py
(mean shift % + PSI). Prints a table and writes
outputs/drift_report.json.

Usage:
    python3 scripts/drift_check.py [--events data/stream_events.csv]
"""
import argparse
import csv
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.drift import compare_periods  # noqa: E402

METRICS = ["bed_requests", "avg_wait_minutes"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", default="data/stream_events.csv")
    ap.add_argument("--outdir", default="outputs")
    args = ap.parse_args()

    with open(args.events, newline="") as f:
        events = list(csv.DictReader(f))
    dates = sorted({e["timestamp"][:10] for e in events})
    baseline_days, recent_days = set(dates[:7]), set(dates[11:14])

    series: dict[tuple[str, str, str], list[float]] = defaultdict(list)
    for e in events:
        period = ("baseline" if e["timestamp"][:10] in baseline_days else
                  "recent" if e["timestamp"][:10] in recent_days else None)
        if period is None:
            continue
        for m in METRICS:
            series[(e["unit"], m, period)].append(float(e[m]))

    report: dict[str, dict] = {}
    print(f"{'unit':<10}{'metric':<18}{'base_mean':>10}{'recent_mean':>12}{'shift%':>8}{'PSI':>7}  drifted")
    for unit in ("ED", "ICU", "MedSurg", "Oncology"):
        for m in METRICS:
            r = compare_periods(series[(unit, m, "baseline")],
                                series[(unit, m, "recent")])
            report[f"{unit}.{m}"] = r
            print(f"{unit:<10}{m:<18}{r['baseline_mean']:>10}{r['recent_mean']:>12}"
                  f"{r['mean_shift_pct']:>8}{r['psi']:>7}  {r['drifted']}")
    os.makedirs(args.outdir, exist_ok=True)
    with open(os.path.join(args.outdir, "drift_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    flagged = [k for k, v in report.items() if v["drifted"]]
    print(f"drifted series: {flagged if flagged else 'none'}")
    print(f"wrote {args.outdir}/drift_report.json")


if __name__ == "__main__":
    main()
