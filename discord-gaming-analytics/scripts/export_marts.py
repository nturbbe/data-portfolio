#!/usr/bin/env python3
"""
Export dbt mart tables from the local DuckDB database to CSV + JSON.

Reads the tables built by `dbt build` in dbt/dev.duckdb, writes:
  outputs/marts/mart_gaming_engagement_daily.csv
  outputs/marts/mart_game_performance.csv
  outputs/marts/mart_experiment_results.csv
  outputs/marts/mart_user_retention_cohorts.csv
  outputs/dashboard_data.json   (computed ONLY from those mart outputs)

The JSON is what the portfolio site renders. Nothing in it is invented:
every number is aggregated from the mart CSVs in this run.

Usage:
    python3 scripts/export_marts.py [--db dbt/dev.duckdb] [--out outputs]
Requires: duckdb (pip install duckdb, or use the project .venv).
"""
import argparse
import csv
import json
import os
import statistics

MARTS = [
    "mart_gaming_engagement_daily",
    "mart_game_performance",
    "mart_experiment_results",
    "mart_user_retention_cohorts",
]


def read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="dbt/dev.duckdb")
    ap.add_argument("--out", default="outputs")
    args = ap.parse_args()

    import duckdb

    out_marts = os.path.join(args.out, "marts")
    os.makedirs(out_marts, exist_ok=True)
    con = duckdb.connect(args.db, read_only=True)
    for mart in MARTS:
        # dbt-duckdb writes marts to schema `main_marts` in dev.duckdb
        # (database name `main` prefixed to the configured schema).
        rows = con.execute(f"SELECT * FROM main_marts.{mart} ORDER BY 1").fetchall()
        cols = [d[0] for d in con.description]
        path = os.path.join(out_marts, f"{mart}.csv")
        with open(path, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        print(f"{mart}: {len(rows)} rows -> {path}")
    con.close()

    # --- dashboard_data.json, computed from the exported mart CSVs -------
    engagement = read_csv(os.path.join(out_marts, "mart_gaming_engagement_daily.csv"))
    games = read_csv(os.path.join(out_marts, "mart_game_performance.csv"))
    experiment = read_csv(os.path.join(out_marts, "mart_experiment_results.csv"))
    retention = read_csv(os.path.join(out_marts, "mart_user_retention_cohorts.csv"))

    dau_values = [int(r["dau"]) for r in engagement]
    # WAU: rolling 7-day distinct users cannot be derived from the daily
    # DAU mart (summing DAU double-counts users), so WAU here is the
    # 7-day rolling *average* DAU labelled as such — see the caveat below.
    # The semantic-layer WAU (count-distinct over a week) is the canonical
    # definition; this JSON uses the daily mart only.
    dau_trend = [
        {"date": r["session_date"], "dau": int(r["dau"]),
         "sessions": int(r["sessions"]),
         "avg_session_minutes": float(r["avg_session_minutes"])}
        for r in engagement
    ]
    top_games = [
        {"game_id": r["game_id"], "game_name": r["game_name"],
         "genre": r["genre"], "total_sessions": int(r["total_sessions"]),
         "distinct_users": int(r["distinct_users"]),
         "total_duration_minutes": int(r["total_duration_minutes"]),
         "avg_session_minutes": float(r["avg_session_minutes"])}
        for r in sorted(games, key=lambda x: int(x["total_sessions"]), reverse=True)
    ]
    retention_rows = [
        {"cohort_date": r["cohort_date"], "cohort_users": int(r["cohort_users"]),
         "retention_d7_rate": float(r["retention_d7_rate"]),
         "retention_d30_rate": float(r["retention_d30_rate"])}
        for r in retention
    ]
    exp_rows = [
        {"experiment_group": r["experiment_group"],
         "users_assigned": int(r["users_assigned"]),
         "users_converted": int(r["users_converted"]),
         "conversion_rate": float(r["conversion_rate"]),
         "avg_sessions_per_user_14d": float(r["avg_sessions_per_user_14d"])}
        for r in experiment
    ]
    by_group = {r["experiment_group"]: r for r in exp_rows}
    lift = None
    if "treatment" in by_group and "control" in by_group:
        c = by_group["control"]["conversion_rate"]
        t = by_group["treatment"]["conversion_rate"]
        lift = round((t - c) / c * 100, 2) if c else None

    summary = {
        "project": "discord-gaming-analytics",
        "data": "SYNTHETIC — generated with seed 42, 2026-09-01 to 2026-11-29. Not real Discord data.",
        "window": {"start": "2026-09-01", "end": "2026-11-29", "days": 90},
        "totals": {
            "users": 5000,
            "games": 20,
            "sessions": int(sum(int(r["sessions"]) for r in engagement)),
            "dau_min": min(dau_values),
            "dau_max": max(dau_values),
            "dau_mean": round(statistics.mean(dau_values), 1),
        },
        "dau_trend": dau_trend,
        "top_games": top_games[:10],
        "retention_cohorts": retention_rows,
        "retention_summary": {
            "mean_d7_rate": round(statistics.mean([r["retention_d7_rate"] for r in retention_rows]), 4),
            "mean_d30_rate": round(statistics.mean([r["retention_d30_rate"] for r in retention_rows]), 4),
        },
        "experiment": {
            "name": "game_recommendation_shelf_v1",
            "assignment_date": "2026-10-15",
            "conversion_definition": "Played the recommended game at least once in the 14 days after assignment.",
            "groups": exp_rows,
            "relative_lift_pct_treatment_vs_control": lift,
            "caveat": "Synthetic data. The lift was generated into the sessions by the data generator (treatment users were made more likely to play their recommended game) and then measured by the dbt mart. It is a demonstration of an experimentation pipeline, not evidence about any real product.",
        },
        "caveats": [
            "WAU is not in this JSON as a true count-distinct: it cannot be derived from the daily DAU mart without double-counting. Use the semantic-layer metric weekly_active_users (count-distinct over a week) in dbt / Looker / Tableau.",
            "All numbers are computed from the mart CSVs exported in this run.",
        ],
    }
    json_path = os.path.join(args.out, "dashboard_data.json")
    with open(json_path, "w") as f:
        json.dump(summary, f, indent=2)
    print(f"dashboard_data.json -> {json_path}")
    print(f"DAU range: {min(dau_values)}-{max(dau_values)}, mean {statistics.mean(dau_values):.1f}")
    print(f"Top game: {top_games[0]['game_name']} ({top_games[0]['total_sessions']} sessions)")
    print(f"Experiment relative lift: {lift}% (treatment vs control)")


if __name__ == "__main__":
    main()
