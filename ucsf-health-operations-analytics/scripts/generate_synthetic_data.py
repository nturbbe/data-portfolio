#!/usr/bin/env python3
"""Generate synthetic health-operations data (seed 42, deterministic).

SYNTHETIC DATA ONLY. Fictional hospital "Fictional General Hospital".
No real patients, no real PHI: encounter IDs are synthetic (ENC-000001),
diagnoses are synthetic groups (DXG-...), no names, no dates of birth,
no MRNs, no addresses. Safe to share as a portfolio artifact.

Outputs (data/raw/):
  units.csv            8 fictional inpatient units
  census_daily.csv     daily bed census per unit, 90 days
  staffing_daily.csv   daily workforce hours per unit x role, 90 days
  encounters.csv       synthetic inpatient encounters (Epic Clarity-style)
  charges.csv          synthetic charge lines linked to encounters

Run:  python3 scripts/generate_synthetic_data.py
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42
START = date(2026, 9, 1)
DAYS = 90
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"

UNITS = [
    ("U01", "Emergency Department", "Emergency", 32),
    ("U02", "Intensive Care Unit", "Critical Care", 24),
    ("U03", "Medical-Surgical A", "Med-Surg", 36),
    ("U04", "Medical-Surgical B", "Med-Surg", 36),
    ("U05", "Telemetry", "Cardiac", 28),
    ("U06", "Step-Down Unit", "Critical Care", 20),
    ("U07", "Oncology", "Specialty", 22),
    ("U08", "Orthopedics", "Surgical", 30),
]

ROLES = ["RN", "CNA", "Tech", "Therapist", "Pharmacist"]
# target occupancy per unit type (drives census generation)
BASE_OCC = {"Emergency": 0.82, "Critical Care": 0.78, "Med-Surg": 0.74,
            "Cardiac": 0.76, "Specialty": 0.70, "Surgical": 0.72}
DIAG_GROUPS = ["DXG-CARD", "DXG-RESP", "DXG-GI", "DXG-ORTHO", "DXG-ONC",
               "DXG-NEURO", "DXG-RENAL", "DXG-GEN"]
PAYERS = ["Medicare", "Medicaid", "Commercial", "Self-Pay", "Other"]
CHARGE_TYPES = ["Room & Board", "Pharmacy", "Laboratory", "Imaging",
                "Procedure", "Therapy"]


def main() -> dict:
    rng = random.Random(SEED)
    RAW.mkdir(parents=True, exist_ok=True)
    dates = [START + timedelta(days=i) for i in range(DAYS)]

    with open(RAW / "units.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["unit_id", "unit_name", "unit_type", "licensed_beds"])
        for u in UNITS:
            w.writerow(u)

    census_rows, staffing_rows = [], []
    for unit_id, _name, utype, beds in UNITS:
        base = BASE_OCC[utype]
        for d in dates:
            # weekend dip + noise, occupancy clamped to [0.45, 0.98]
            wknd = -0.05 if d.weekday() >= 5 else 0.0
            occ = max(0.45, min(0.98, base + wknd + rng.uniform(-0.06, 0.06)))
            census = int(round(beds * occ))
            adm = int(round(census * rng.uniform(0.12, 0.22)))
            dis = int(round(census * rng.uniform(0.12, 0.22)))
            census_rows.append([d.isoformat(), unit_id, beds, census,
                                round(census / beds, 4), adm, dis,
                                beds - census])
            for role in ROLES:
                # staffing scales with census; RN heaviest
                per_bed = {"RN": 5.2, "CNA": 2.4, "Tech": 1.6,
                           "Therapist": 0.9, "Pharmacist": 0.7}[role]
                sched = round(census * per_bed * rng.uniform(0.92, 1.05), 1)
                worked = round(sched * rng.uniform(0.94, 1.02), 1)
                ot = round(max(0.0, worked - sched) + rng.uniform(0, 4), 1)
                agency = round(sched * rng.uniform(0.0, 0.08), 1)
                staff = max(1, int(round(sched / 8)))
                staffing_rows.append([d.isoformat(), unit_id, role, staff,
                                      sched, worked, ot, agency])

    with open(RAW / "census_daily.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["census_date", "unit_id", "licensed_beds", "census",
                    "occupancy_rate", "admissions", "discharges",
                    "available_beds"])
        w.writerows(census_rows)

    with open(RAW / "staffing_daily.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["staff_date", "unit_id", "role", "staff_count",
                    "scheduled_hours", "worked_hours", "overtime_hours",
                    "agency_hours"])
        w.writerows(staffing_rows)

    # Encounters: ~3,000 synthetic inpatient stays across the 90 days.
    enc_rows, chg_rows = [], []
    n_enc = 3000
    for i in range(1, n_enc + 1):
        unit_id, _n, utype, _b = rng.choice(UNITS)
        admit = rng.choice(dates)
        los = max(1, int(round(rng.expovariate(1 / 3.2))))
        disch = min(admit + timedelta(days=los),
                    START + timedelta(days=DAYS - 1))
        los = max(1, (disch - admit).days)
        diag = rng.choice(DIAG_GROUPS)
        payer = rng.choices(PAYERS, weights=[34, 22, 32, 6, 6])[0]
        charge = round(los * rng.uniform(2800, 5200)
                       + rng.uniform(400, 3500), 2)
        enc_rows.append([f"ENC-{i:06d}", unit_id, admit.isoformat(),
                         disch.isoformat(), los, diag, payer, charge])
        n_lines = rng.randint(2, 6)
        remaining = charge
        for j in range(n_lines):
            amt = round(remaining / (n_lines - j) * rng.uniform(0.5, 1.4), 2) \
                if j < n_lines - 1 else round(remaining, 2)
            amt = max(10.0, amt)
            remaining = round(remaining - amt, 2)
            chg_rows.append([f"CHG-{i:06d}-{j+1}", f"ENC-{i:06d}",
                             rng.choice(CHARGE_TYPES), amt,
                             admit.isoformat()])

    with open(RAW / "encounters.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["encounter_id", "unit_id", "admit_date", "discharge_date",
                    "length_of_stay_days", "diagnosis_group", "payer_type",
                    "total_charge_usd"])
        w.writerows(enc_rows)

    with open(RAW / "charges.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["charge_id", "encounter_id", "charge_type",
                    "amount_usd", "charge_date"])
        w.writerows(chg_rows)

    counts = {"units": len(UNITS), "census_daily": len(census_rows),
              "staffing_daily": len(staffing_rows),
              "encounters": len(enc_rows), "charges": len(chg_rows)}
    for k, v in counts.items():
        print(f"{k}: {v}")
    return counts


if __name__ == "__main__":
    main()
