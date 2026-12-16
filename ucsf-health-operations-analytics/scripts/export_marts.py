#!/usr/bin/env python3
"""Export dbt mart outputs to CSV + dashboard JSON for the BI specs.

Reads the DuckDB file produced by `dbt build` (dbt/dev.duckdb) and
writes outputs/marts/*.csv and outputs/dashboard_data.json.
Run from the project root:  python3 scripts/export_marts.py
"""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "dbt" / "dev.duckdb"
OUT = ROOT / "outputs" / "marts"

MARTS = ["mart_unit_occupancy_daily", "mart_workforce_daily",
         "mart_encounter_summary"]


def main():
    import duckdb
    OUT.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(DB), read_only=True)
    result = {}
    for mart in MARTS:
        rows = con.execute(f"select * from main_marts.{mart}").fetchall()
        cols = [d[0] for d in con.description]
        with open(OUT / f"{mart}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(cols)
            w.writerows(rows)
        print(f"{mart}: {len(rows)} rows, {len(cols)} cols")
        result[mart] = len(rows)
    # headline metrics for the BI specs / README
    q = con.execute("""
        select count(*) as days, avg(occupancy_rate) as avg_occ,
               max(occupancy_rate) as max_occ,
               sum(admissions) as admissions, sum(discharges) as discharges,
               sum(census) as patient_days
        from main_marts.mart_unit_occupancy_daily
    """).fetchone()
    w = con.execute("""
        select sum(worked_hours) as worked, sum(overtime_hours) as ot,
               sum(agency_hours) as agency
        from main_marts.mart_workforce_daily
    """).fetchone()
    # Hours per patient day = total worked hours / total patient days
    # (computed at unit-day grain, not averaged across role rows).
    hppd = round(w[0] / q[5], 2)
    e = con.execute("""
        select count(*) as encounters, avg(length_of_stay_days) as avg_los,
               sum(total_charge_usd) as charges,
               avg(total_charge_usd) as avg_charge,
               sum(case when charge_reconciled then 1 else 0 end) as reconciled
        from main_marts.mart_encounter_summary
    """).fetchone()
    metrics = {
        "occupancy": {"days": q[0], "avg_occupancy_rate": round(q[1], 4),
                      "max_occupancy_rate": round(q[2], 4),
                      "admissions": q[3], "discharges": q[4],
                      "patient_days": q[5]},
        "workforce": {"worked_hours": round(w[0], 1),
                      "overtime_hours": round(w[1], 1),
                      "agency_hours": round(w[2], 1),
                      "avg_hours_per_patient_day": hppd,
                      "overtime_share": round(w[1] / w[0], 4)},
        "encounters": {"encounters": e[0], "avg_los_days": round(e[1], 2),
                       "total_charges_usd": round(e[2], 2),
                       "avg_charge_usd": round(e[3], 2),
                       "reconciled": e[4],
                       "reconciliation_rate": round(e[4] / e[0], 4)},
    }
    (ROOT / "outputs" / "dashboard_data.json").write_text(
        json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    main()
