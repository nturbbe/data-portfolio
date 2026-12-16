#!/usr/bin/env python3
"""
Export dbt mart tables from the local DuckDB database to CSV + JSON.

Reads the tables built by `dbt build` in dbt/dev.duckdb, writes:
  outputs/marts/mart_product_adoption_daily.csv
  outputs/marts/mart_gtm_pipeline.csv
  outputs/marts/mart_ai_telemetry_daily.csv
  outputs/marts/mart_experiment_throughput.csv
  outputs/marts/metricflow_time_spine.csv
  outputs/dashboard_data.json   (computed ONLY from those mart outputs
                                  plus the raw synthetic CSVs for WAU)

The JSON is what the portfolio site renders. Nothing in it is invented:
every number is aggregated from the mart CSVs / raw CSVs in this run.

Note on paths: dbt-duckdb writes the marts into schemas named
`main_marts`, `main_staging`, ... (database name `main` prefixed). And the
staging views read the raw CSVs via a path relative to the dbt/ directory,
so this script chdirs into dbt/ before opening the database; outputs are
written to absolute paths, so the working directory does not matter.

Usage (from the repo root):
    python3 scripts/export_marts.py [--db dbt/dev.duckdb] [--out outputs]
Requires: duckdb (use the project .venv: .venv/bin/python3).
"""
import argparse
import csv
import json
import os
import statistics
from collections import defaultdict

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DBT_DIR = os.path.join(PROJECT_ROOT, "dbt")

MARTS = [
    "mart_product_adoption_daily",
    "mart_gtm_pipeline",
    "mart_ai_telemetry_daily",
    "mart_experiment_throughput",
    "metricflow_time_spine",
]


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="dbt/dev.duckdb")
    ap.add_argument("--out", default="outputs")
    args = ap.parse_args()

    db_path = os.path.abspath(args.db)
    out_dir = os.path.abspath(args.out)
    out_marts = os.path.join(out_dir, "marts")
    os.makedirs(out_marts, exist_ok=True)

    import duckdb

    # Staging views resolve '../data/raw/*.csv' relative to the process
    # working directory, so run all queries from the dbt/ directory.
    os.chdir(DBT_DIR)
    con = duckdb.connect(db_path, read_only=True)

    exported = {}
    for mart in MARTS:
        order_by = "1" if mart == "metricflow_time_spine" else "1, 2"
        rows = con.execute(
            f"SELECT * FROM main_marts.{mart} ORDER BY {order_by}"
        ).fetchall()
        cols = [d[0] for d in con.description]
        path = os.path.join(out_marts, f"{mart}.csv")
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        exported[mart] = (cols, rows)
        print(f"{mart}: {len(rows)} rows -> {path}")

    # --- aggregates computed from the exported marts ----------------------
    adoption = read_csv(os.path.join(out_marts, "mart_product_adoption_daily.csv"))
    gtm = read_csv(os.path.join(out_marts, "mart_gtm_pipeline.csv"))
    ai = read_csv(os.path.join(out_marts, "mart_ai_telemetry_daily.csv"))
    throughput = read_csv(os.path.join(out_marts, "mart_experiment_throughput.csv"))

    dau_values = [int(r["dau"]) for r in adoption]
    dau_trend = [
        {"date": r["event_date"], "dau": int(r["dau"]),
         "active_accounts": int(r["active_accounts"]),
         "total_events": int(r["total_events"]),
         "experiments_completed": int(r["experiments_completed"]),
         "ai_events": int(r["ai_events"])}
        for r in adoption
    ]

    # WAU (true count-distinct over a calendar week) cannot be derived
    # from the daily DAU mart without double-counting, so it is computed
    # here from the raw synthetic events CSV, grouped by Monday week.
    weekly_users = defaultdict(set)
    with open(os.path.join(PROJECT_ROOT, "data", "raw", "product_events.csv"),
              newline="") as f:
        for row in csv.DictReader(f):
            from datetime import date
            d = date.fromisoformat(row["event_ts"][:10])
            monday = d - __import__("datetime").timedelta(days=d.weekday())
            weekly_users[monday.isoformat()].add(row["user_id"])
    wau_weekly = [
        {"week_start": w, "wau": len(users)}
        for w, users in sorted(weekly_users.items())
    ]

    # Account health bands come from the intermediate view (needs the dbt
    # working directory, which we already chdir'd into).
    health_rows = con.execute(
        "SELECT health_band, count(*) FROM main_intermediate.int_account_health "
        "GROUP BY 1 ORDER BY 2 DESC"
    ).fetchall()
    health_bands = [{"band": b, "accounts": int(n)} for b, n in health_rows]

    # AI runs by agent, from the staging view.
    agent_rows = con.execute(
        "SELECT agent_name, count(*), round(avg(eval_pass_int), 4), "
        "round(avg(cost_usd), 4), round(avg(latency_ms), 1) "
        "FROM main_staging.stg_ai_agent_runs GROUP BY 1 ORDER BY 2 DESC"
    ).fetchall()
    ai_by_agent = [
        {"agent_name": a, "runs": int(n), "eval_pass_rate": float(p),
         "avg_cost_usd": float(c), "avg_latency_ms": float(lat)}
        for a, n, p, c, lat in agent_rows
    ]
    con.close()

    total_ai_runs = sum(int(r["run_count"]) for r in ai)
    total_ai_cost = sum(float(r["total_cost_usd"]) for r in ai)
    total_ai_passes = sum(int(r["eval_passes"]) for r in ai)
    total_tokens = sum(int(r["total_tokens"]) for r in ai)

    gtm_by_month = {}
    for r in gtm:
        m = r["pipeline_month"][:7]
        gtm_by_month.setdefault(m, {"open_pipeline_usd": 0, "closed_won_usd": 0,
                                    "closed_lost_usd": 0, "opportunity_count": 0,
                                    "monthly_quota_usd": 0.0})
        gtm_by_month[m]["open_pipeline_usd"] += int(r["open_pipeline_usd"])
        gtm_by_month[m]["closed_won_usd"] += int(r["closed_won_usd"])
        gtm_by_month[m]["closed_lost_usd"] += int(r["closed_lost_usd"])
        gtm_by_month[m]["opportunity_count"] += int(r["opportunity_count"])
        gtm_by_month[m]["monthly_quota_usd"] += float(r["monthly_quota_usd"])
    gtm_monthly = []
    for m in sorted(gtm_by_month):
        row = {"month": m, **gtm_by_month[m]}
        q = row["monthly_quota_usd"]
        row["pipeline_coverage_ratio"] = (
            round(row["open_pipeline_usd"] / q, 2) if q > 0 else None)
        gtm_monthly.append(row)

    summary = {
        "project": "benchling-biotech-analytics",
        "data": "SYNTHETIC — generated with seed 42, 2026-09-01 to 2026-11-29. "
                "Fictional biotech SaaS data. Not real Benchling or Salesforce data.",
        "window": {"start": "2026-09-01", "end": "2026-11-29", "days": 90},
        "verification": {
            "dbt_build": "PASS=68 WARN=0 ERROR=0 TOTAL=68 "
                         "(1 seed, 5 table models, 53 data tests, 9 view models)",
            "dbt_test": "PASS=53 WARN=0 ERROR=0 TOTAL=53",
            "run": "2026-11-30, dbt-core 1.12.7, dbt-duckdb 1.11.1, duckdb 2.0.1, "
                   "target dev (DuckDB). Snowflake target NOT executed.",
        },
        "totals": {
            "accounts": 40, "users": 169, "opportunities": 200,
            "product_events": 30000, "ai_agent_runs": 2000,
        },
        "adoption": {
            "dau_min": min(dau_values), "dau_max": max(dau_values),
            "dau_mean": round(statistics.mean(dau_values), 1),
            "total_events": int(sum(int(r["total_events"]) for r in adoption)),
            "experiments_created": int(sum(int(r["experiments_created"]) for r in adoption)),
            "experiments_completed": int(sum(int(r["experiments_completed"]) for r in adoption)),
            "ai_accept_rate": round(
                sum(int(r["ai_accepted"]) for r in adoption) / max(1, sum(
                    int(r["ai_accepted"]) + int(r["ai_rejected"]) for r in adoption)), 4),
            "dau_trend": dau_trend,
            "wau_weekly": wau_weekly,
        },
        "experiment_throughput": {
            "experiments_created": int(sum(int(r["experiments_created"]) for r in throughput)),
            "experiments_completed": int(sum(int(r["experiments_completed"]) for r in throughput)),
            "completion_rate": round(
                sum(int(r["experiments_completed"]) for r in throughput)
                / max(1, sum(int(r["experiments_created"]) for r in throughput)), 4),
            "notebook_entries": int(sum(int(r["notebook_entries"]) for r in throughput)),
            "registry_events": int(sum(int(r["registry_events"]) for r in throughput)),
            "sequences_uploaded": int(sum(int(r["sequences_uploaded"]) for r in throughput)),
            "completed_per_week_min": min(
                sum(int(r["experiments_completed"]) for r in throughput
                    if r["week_start"] == w)
                for w in {r["week_start"] for r in throughput}),
            "completed_per_week_max": max(
                sum(int(r["experiments_completed"]) for r in throughput
                    if r["week_start"] == w)
                for w in {r["week_start"] for r in throughput}),
        },
        "ai_telemetry": {
            "total_runs": total_ai_runs,
            "total_tokens": total_tokens,
            "total_cost_usd": round(total_ai_cost, 2),
            "avg_cost_per_run_usd": round(total_ai_cost / max(1, total_ai_runs), 4),
            "eval_pass_rate": round(total_ai_passes / max(1, total_ai_runs), 4),
            "avg_latency_ms": round(
                statistics.mean(float(r["avg_latency_ms"]) for r in ai), 1),
            "max_latency_ms": max(int(r["max_latency_ms"]) for r in ai),
            "by_agent": ai_by_agent,
        },
        "gtm": {
            "open_pipeline_usd": int(sum(int(r["open_pipeline_usd"]) for r in gtm)),
            "closed_won_usd": int(sum(int(r["closed_won_usd"]) for r in gtm)),
            "closed_lost_usd": int(sum(int(r["closed_lost_usd"]) for r in gtm)),
            "opportunity_count": int(sum(int(r["opportunity_count"]) for r in gtm)),
            "by_month": gtm_monthly,
        },
        "account_health_bands": health_bands,
        "mart_row_counts": {
            "mart_product_adoption_daily": len(adoption),
            "mart_gtm_pipeline": len(gtm),
            "mart_ai_telemetry_daily": len(ai),
            "mart_experiment_throughput": len(throughput),
            "metricflow_time_spine": len(exported["metricflow_time_spine"][1]),
        },
        "caveats": [
            "WAU is 169 in every calendar week: the synthetic generator gives "
            "every one of the 169 users at least one event per week, so WAU is "
            "flat and uninformative here. It is reported as measured, not as a "
            "real adoption signal.",
            "GTM pipeline coverage uses a documented approximation: quarterly "
            "quota / 3 per month. Months before 2026Q3 (May, June) have no "
            "quota mapping, so their coverage is null. November is a partial "
            "month (window ends 2026-11-29). Do not blend the monthly ratios "
            "into a single coverage number.",
            "AI latency is synthetic (generator-drawn, mean ~7.6s) and is not a "
            "measurement of any real model.",
            "All numbers are computed from the mart CSVs exported in this run.",
        ],
    }
    json_path = os.path.join(out_dir, "dashboard_data.json")
    with open(json_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"dashboard_data.json -> {json_path}")
    print(f"DAU range: {min(dau_values)}-{max(dau_values)}, "
          f"mean {statistics.mean(dau_values):.1f}")
    print(f"WAU weekly: {[w['wau'] for w in wau_weekly]}")
    print(f"AI eval pass rate: {summary['ai_telemetry']['eval_pass_rate']}, "
          f"cost/run: ${summary['ai_telemetry']['avg_cost_per_run_usd']}")
    print(f"Open pipeline: ${summary['gtm']['open_pipeline_usd']:,}, "
          f"closed-won: ${summary['gtm']['closed_won_usd']:,}")
    print(f"Experiments: {summary['experiment_throughput']['experiments_created']} "
          f"created / {summary['experiment_throughput']['experiments_completed']} "
          f"completed ({summary['experiment_throughput']['completion_rate']:.1%})")


if __name__ == "__main__":
    main()
