#!/usr/bin/env python3
"""
Prompt evaluation harness: prompt v1 vs v2 on the synthetic notes.

For each note in data/synthetic_notes.csv and each prompt version,
run the stand-in extractor and score it against ground truth:

* per-field exact-match accuracy (a correct ``null`` on an unstated
  field counts as correct)
* abstention rate = share of fields predicted null
* correct abstention = predicted null AND ground truth null
* missed field = predicted null BUT ground truth stated
  (abstention on a field that was actually there)
* mean / p95 latency_ms (wall time around the stand-in call)

Writes outputs/eval_results.json and outputs/eval_summary.csv.

IMPORTANT: these numbers measure the rule-based STAND-IN's two
extraction policies, not a real LLM. Swap in a real LLM client and
the numbers will change; the harness, metrics, and ground truth
stay the same.

Usage:
    python3 scripts/run_eval.py [--notes data/synthetic_notes.csv]
"""
import argparse
import csv
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.extractor import FIELDS, extract_fields  # noqa: E402

LABEL_FIELDS = ["department", "request_type", "priority"]
INT_FIELDS = ["beds_needed", "follow_up_days"]


def _truth(row: dict) -> dict:
    out = {f: row[f] for f in LABEL_FIELDS}
    for f in INT_FIELDS:
        out[f] = int(row[f]) if row[f] != "" else None
    return out


def _percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    idx = min(len(ordered) - 1, max(0, int(pct / 100 * len(ordered))))
    return ordered[idx]


def evaluate(rows: list[dict], prompt_version: str) -> dict:
    per_field_correct = {f: 0 for f in FIELDS}
    per_field_n = {f: 0 for f in FIELDS}
    abstained = 0
    correct_abstain = 0
    missed = 0
    total_fields = 0
    latencies: list[float] = []
    for row in rows:
        truth = _truth(row)
        started = time.perf_counter()
        result = extract_fields(row["note_text"], prompt_version=prompt_version)
        latencies.append((time.perf_counter() - started) * 1000)
        pred = result["fields"]
        for f in FIELDS:
            per_field_n[f] += 1
            total_fields += 1
            if pred[f] == truth[f]:
                per_field_correct[f] += 1
            if pred[f] is None:
                abstained += 1
                if truth[f] is None:
                    correct_abstain += 1
                else:
                    missed += 1
    n_correct = sum(per_field_correct.values())
    return {
        "prompt_version": prompt_version,
        "n_notes": len(rows),
        "overall_accuracy": round(n_correct / total_fields, 4) if total_fields else 0.0,
        "per_field_accuracy": {
            f: round(per_field_correct[f] / per_field_n[f], 4) for f in FIELDS
        },
        "abstention_rate": round(abstained / total_fields, 4) if total_fields else 0.0,
        "correct_abstentions": correct_abstain,
        "missed_fields_abstained_despite_stated": missed,
        "mean_latency_ms": round(sum(latencies) / len(latencies), 3) if latencies else 0.0,
        "p95_latency_ms": round(_percentile(latencies, 95), 3),
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--notes", default="data/synthetic_notes.csv")
    ap.add_argument("--outdir", default="outputs")
    args = ap.parse_args()

    with open(args.notes, newline="") as f:
        rows = list(csv.DictReader(f))
    os.makedirs(args.outdir, exist_ok=True)

    results = {v: evaluate(rows, v) for v in ("v1", "v2")}
    with open(os.path.join(args.outdir, "eval_results.json"), "w") as f:
        json.dump(results, f, indent=2)
    with open(os.path.join(args.outdir, "eval_summary.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["prompt_version", "n_notes", "overall_accuracy",
                    "abstention_rate", "correct_abstentions",
                    "missed_fields", "mean_latency_ms", "p95_latency_ms"])
        for v in ("v1", "v2"):
            r = results[v]
            w.writerow([v, r["n_notes"], r["overall_accuracy"], r["abstention_rate"],
                        r["correct_abstentions"],
                        r["missed_fields_abstained_despite_stated"],
                        r["mean_latency_ms"], r["p95_latency_ms"]])

    for v in ("v1", "v2"):
        r = results[v]
        print(f"[{v}] n={r['n_notes']} accuracy={r['overall_accuracy']} "
              f"abstention={r['abstention_rate']} "
              f"correct_abstain={r['correct_abstentions']} missed={r['missed_fields_abstained_despite_stated']} "
              f"mean_latency_ms={r['mean_latency_ms']} p95_latency_ms={r['p95_latency_ms']}")
        print(f"[{v}] per-field: {r['per_field_accuracy']}")
    print(f"wrote {args.outdir}/eval_results.json, {args.outdir}/eval_summary.csv")


if __name__ == "__main__":
    main()
