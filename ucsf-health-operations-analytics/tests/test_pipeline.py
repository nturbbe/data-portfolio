"""Pytest suite for the generator + transform logic (synthetic data only)."""
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import generate_synthetic_data as gen  # noqa: E402
import spark_pipeline as sp  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"

PHI_COLS = {"patient_name", "mrn", "ssn", "dob", "date_of_birth",
            "address", "phone", "email", "full_name"}


def _rows(name):
    with open(RAW / name, newline="") as f:
        return list(csv.DictReader(f))


def test_generator_counts():
    counts = gen.main()
    assert counts["units"] == 8
    assert counts["census_daily"] == 720  # 8 units x 90 days
    assert counts["staffing_daily"] == 3600  # 8 x 5 roles x 90 days
    assert counts["encounters"] == 3000
    assert 6000 <= counts["charges"] <= 18000  # 2-6 lines per encounter


def test_no_phi_columns():
    for name in ["units.csv", "census_daily.csv", "staffing_daily.csv",
                 "encounters.csv", "charges.csv"]:
        rows = _rows(name)
        assert rows, name
        assert not (PHI_COLS & set(rows[0].keys())), name


def test_occupancy_in_range():
    for r in _rows("census_daily.csv"):
        occ = float(r["occupancy_rate"])
        assert 0.0 <= occ <= 1.0
        assert int(r["census"]) + int(r["available_beds"]) == int(r["licensed_beds"])


def test_encounter_los_and_dates():
    for r in _rows("encounters.csv"):
        assert int(r["length_of_stay_days"]) >= 1
        assert r["discharge_date"] >= r["admit_date"]
        assert float(r["total_charge_usd"]) > 0
        assert r["encounter_id"].startswith("ENC-")


def test_charge_lines_reference_encounters():
    enc_ids = {r["encounter_id"] for r in _rows("encounters.csv")}
    for r in _rows("charges.csv"):
        assert r["encounter_id"] in enc_ids
        assert float(r["amount_usd"]) >= 0


def test_transform_unit_daily_ops():
    census = _rows("census_daily.csv")
    staffing = _rows("staffing_daily.csv")
    ops = sp.build_unit_daily_ops(census, staffing)
    assert len(ops) == len(census) == 720
    for o in ops:
        assert 0.0 <= o["occupancy_rate"] <= 1.0
        assert o["hours_per_patient_day"] > 0
        assert 0.0 <= o["overtime_share"] <= 1.0
        assert 0.0 <= o["agency_share"] <= 1.0


def test_transform_encounter_summary_reconciles():
    enc = _rows("encounters.csv")
    chg = _rows("charges.csv")
    rows, mismatches = sp.build_encounter_summary(enc, chg)
    assert len(rows) == 3000
    assert mismatches == 0
    assert all(r["charge_reconciled"] for r in rows)
    assert all(r["charge_line_count"] >= 2 for r in rows)


def test_determinism():
    # Re-running the generator must reproduce identical files.
    before = {n: (RAW / n).read_bytes() for n in
              ["units.csv", "census_daily.csv", "staffing_daily.csv",
               "encounters.csv", "charges.csv"]}
    gen.main()
    for n, b in before.items():
        assert (RAW / n).read_bytes() == b, n
