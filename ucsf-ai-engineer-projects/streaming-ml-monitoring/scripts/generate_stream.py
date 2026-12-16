#!/usr/bin/env python3
"""
Generate SYNTHETIC streaming hospital-operations events.

All events are invented with a fixed random seed (42). They are NOT
real hospital data, NOT Epic data, and contain NO patient data at
all — only hourly aggregate counts per fictional unit (ED, ICU,
MedSurg, Oncology) over 14 days.

Designed-in signal (so the monitor has something real to find):
* Days 12-14: a surge — wait times x1.35 and bed requests x1.25
  for ED and MedSurg (drift the drift check should flag).
* Day 8, 14:00: a one-hour ED spike (wait 120 min) the alerting
  should catch.

Output: data/stream_events.csv — 14 days x 24 hours x 4 units
= 1,344 events.

Usage:
    python3 scripts/generate_stream.py [--seed 42]
"""
import argparse
import csv
import math
import os
import random
from datetime import datetime, timedelta

SEED = 42
START = datetime(2026, 11, 2, 0, 0)
DAYS = 14
UNITS = {
    # unit: (base bed_requests/hr, base avg_wait_min)
    "ED": (18, 45),
    "ICU": (6, 20),
    "MedSurg": (12, 30),
    "Oncology": (8, 25),
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--out", default="data/stream_events.csv")
    args = ap.parse_args()

    rng = random.Random(args.seed)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)

    rows = []
    for day in range(DAYS):
        for hour in range(24):
            ts = START + timedelta(days=day, hours=hour)
            # Diurnal pattern: busiest mid-afternoon.
            diurnal = 1 + 0.35 * math.sin((hour - 14) / 24 * 2 * math.pi)
            weekday = 1.10 if ts.weekday() < 5 else 0.90
            for unit, (base_req, base_wait) in UNITS.items():
                unit_surge_req, unit_surge_wait = 1.0, 1.0
                if day >= 11 and unit in ("ED", "MedSurg"):
                    unit_surge_req, unit_surge_wait = 1.25, 1.35
                bed_requests = max(
                    0, round(base_req * diurnal * weekday * unit_surge_req
                             * rng.gauss(1.0, 0.12)))
                wait = max(
                    2.0, round(base_wait * diurnal * unit_surge_wait
                               * rng.gauss(1.0, 0.15), 1))
                # One-hour ED spike, day 8 at 14:00.
                if day == 7 and hour == 14 and unit == "ED":
                    wait, bed_requests = 120.0, 40
                admissions = max(0, round(bed_requests * rng.uniform(0.5, 0.8)))
                discharges = max(0, round(bed_requests * rng.uniform(0.4, 0.7)))
                ed_arrivals = (
                    max(0, round(bed_requests * rng.uniform(1.2, 1.8)))
                    if unit == "ED" else 0
                )
                rows.append({
                    "timestamp": ts.isoformat(),
                    "unit": unit,
                    "bed_requests": bed_requests,
                    "avg_wait_minutes": wait,
                    "admissions": admissions,
                    "discharges": discharges,
                    "ed_arrivals": ed_arrivals,
                })

    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["timestamp", "unit", "bed_requests",
                                          "avg_wait_minutes", "admissions",
                                          "discharges", "ed_arrivals"])
        w.writeheader()
        w.writerows(rows)

    print(f"seed={args.seed}")
    print(f"events: {len(rows)} ({DAYS} days x 24h x {len(UNITS)} units)")
    print(f"window: {rows[0]['timestamp']} to {rows[-1]['timestamp']}")
    print(f"designed surge: days 12-14, ED + MedSurg (wait x1.35, bed_requests x1.25)")
    print(f"designed spike: day 8 14:00 ED wait=120 min, bed_requests=40")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
