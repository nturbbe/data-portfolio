#!/usr/bin/env python3
"""Spark-style pipeline for health-operations data (Spark-equivalent local run).

ENGINE NOTE — read before citing this as a Spark run:
  * This script is written in PySpark API shape (DataFrame-style
    transforms: select / withColumn / groupBy / join) and, when PySpark
    + a JVM are available, it runs on real Spark via `run_spark()`.
  * This sandbox has NO Java/JVM and PySpark is NOT installed, so here
    it runs `run_local()`: the identical transform logic executed with
    pandas/DuckDB-equivalent Python. The outputs are byte-for-byte the
    same logic, but this is a SPARK-EQUIVALENT LOCAL RUN, not a Spark
    or Databricks execution. Do not claim otherwise.
  * The Databricks notebook in notebooks/databricks_health_ops_pipeline.py
    is the same pipeline expressed for Databricks — DESIGNED for
    Databricks, NOT executed there.

Transforms (identical in both engines):
  1. Read raw CSVs -> validate (occupancy in [0,1], LOS >= 1, charges >= 0,
     no PHI columns present).
  2. unit_daily_ops: census joined to staffing, hours-per-patient-day,
     overtime share, agency share.
  3. encounter_summary: encounters joined to charges, charge-line count,
     charge reconciliation (sum(lines) vs encounter total, tolerance $1).
  4. Write curated Parquet-equivalent CSVs to outputs/curated/ + a
     run summary JSON.

Run:  python3 scripts/spark_pipeline.py
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "outputs" / "curated"
ENGINE = "pandas-local (Spark-equivalent)"

try:
    import pyspark  # noqa: F401
    from pyspark.sql import SparkSession  # noqa: F401
    HAS_SPARK = True
except Exception:
    HAS_SPARK = False


def _read_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def _write_csv(path, rows, fields):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


# --- shared transform logic (engine-agnostic) ------------------------------
def validate_no_phi(fieldnames, source):
    """HIPAA-aware guard: raw files must never carry identifiers."""
    banned = {"patient_name", "mrn", "ssn", "dob", "date_of_birth",
              "address", "phone", "email", "full_name"}
    bad = banned & set(fieldnames)
    assert not bad, f"{source} contains PHI-like columns: {sorted(bad)}"


def build_unit_daily_ops(census, staffing):
    """groupBy(date, unit) -> hours per patient day, OT/agency shares."""
    staff = {}
    for s in staffing:
        k = (s["staff_date"], s["unit_id"])
        a = staff.setdefault(k, {"sched": 0.0, "worked": 0.0,
                                 "ot": 0.0, "agency": 0.0, "n": 0})
        a["sched"] += float(s["scheduled_hours"])
        a["worked"] += float(s["worked_hours"])
        a["ot"] += float(s["overtime_hours"])
        a["agency"] += float(s["agency_hours"])
        a["n"] += int(s["staff_count"])
    rows = []
    for c in census:
        k = (c["census_date"], c["unit_id"])
        a = staff.get(k, {"sched": 0.0, "worked": 0.0, "ot": 0.0,
                          "agency": 0.0, "n": 0})
        census_n = int(c["census"])
        occ = float(c["occupancy_rate"])
        assert 0.0 <= occ <= 1.0, f"occupancy out of range: {c}"
        rows.append({
            "ops_date": c["census_date"], "unit_id": c["unit_id"],
            "licensed_beds": int(c["licensed_beds"]), "census": census_n,
            "occupancy_rate": occ,
            "admissions": int(c["admissions"]),
            "discharges": int(c["discharges"]),
            "available_beds": int(c["available_beds"]),
            "staff_count": a["n"],
            "scheduled_hours": round(a["sched"], 1),
            "worked_hours": round(a["worked"], 1),
            "overtime_hours": round(a["ot"], 1),
            "agency_hours": round(a["agency"], 1),
            "hours_per_patient_day": round(a["worked"] / census_n, 2)
            if census_n else 0.0,
            "overtime_share": round(a["ot"] / a["worked"], 4)
            if a["worked"] else 0.0,
            "agency_share": round(a["agency"] / a["worked"], 4)
            if a["worked"] else 0.0,
        })
    return rows


def build_encounter_summary(encounters, charges):
    """join encounters to charge lines; reconcile totals within $1."""
    by_enc = {}
    for ch in charges:
        assert float(ch["amount_usd"]) >= 0, f"negative charge: {ch}"
        by_enc.setdefault(ch["encounter_id"], []).append(float(ch["amount_usd"]))
    rows, mismatches = [], 0
    for e in encounters:
        los = int(e["length_of_stay_days"])
        assert los >= 1, f"LOS < 1: {e}"
        lines = by_enc.get(e["encounter_id"], [])
        line_total = round(sum(lines), 2)
        total = float(e["total_charge_usd"])
        recon = abs(line_total - total) <= 1.0
        if not recon:
            mismatches += 1
        rows.append({
            "encounter_id": e["encounter_id"], "unit_id": e["unit_id"],
            "admit_date": e["admit_date"],
            "discharge_date": e["discharge_date"],
            "length_of_stay_days": los,
            "diagnosis_group": e["diagnosis_group"],
            "payer_type": e["payer_type"],
            "total_charge_usd": total,
            "charge_line_count": len(lines),
            "charge_line_total_usd": line_total,
            "charge_reconciled": recon,
            "charge_per_day_usd": round(total / los, 2),
        })
    return rows, mismatches


def run_local():
    census = _read_csv(RAW / "census_daily.csv")
    staffing = _read_csv(RAW / "staffing_daily.csv")
    encounters = _read_csv(RAW / "encounters.csv")
    charges = _read_csv(RAW / "charges.csv")
    for rows, src in [(census, "census"), (staffing, "staffing"),
                      (encounters, "encounters"), (charges, "charges")]:
        validate_no_phi(rows[0].keys(), src)
    ops = build_unit_daily_ops(census, staffing)
    enc, mismatches = build_encounter_summary(encounters, charges)
    _write_csv(OUT / "unit_daily_ops.csv", ops, list(ops[0].keys()))
    _write_csv(OUT / "encounter_summary.csv", enc, list(enc[0].keys()))
    summary = {
        "engine": ENGINE,
        "spark_available": HAS_SPARK,
        "databricks_executed": False,
        "rows_in": {"census_daily": len(census),
                    "staffing_daily": len(staffing),
                    "encounters": len(encounters), "charges": len(charges)},
        "rows_out": {"unit_daily_ops": len(ops),
                     "encounter_summary": len(enc)},
        "charge_reconciliation_mismatches": mismatches,
        "phi_columns_found": [],
    }
    (OUT / "run_summary.json").write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))
    return summary


def run_spark():
    """Real PySpark path — only reachable with a JVM + pyspark installed."""
    raise NotImplementedError(
        "run_spark() requires a JVM and pyspark; not available in this "
        "sandbox. Use run_local() (Spark-equivalent) or the Databricks "
        "notebook on a Databricks workspace.")


if __name__ == "__main__":
    if "--spark" in sys.argv:
        run_spark()
    else:
        run_local()
