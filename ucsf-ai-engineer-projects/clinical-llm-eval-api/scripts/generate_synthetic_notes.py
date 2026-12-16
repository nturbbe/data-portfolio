#!/usr/bin/env python3
"""
Generate SYNTHETIC clinical-operations notes for the UCSF AI Engineer
side project.

All notes are invented with a fixed random seed (42). They are NOT
real patient data, NOT real clinical notes, NOT Epic data, and contain
NO PHI: patients are referenced only as fictional IDs (SYN-P001...),
no names, no dates of birth, no MRNs, no real dates of care.

Each note is a short operations note with labelled lines plus a
narrative sentence. The labelled lines ARE the ground truth. The
narrative sometimes contains distractors on purpose (another case's
priority, beds freed yesterday, a review N days ago) so the prompt
evaluation can measure whether a prompt version is fooled by them.

Output (data/):
  synthetic_notes.csv  120 notes: note_id, note_text, department,
                       request_type, priority, beds_needed,
                       follow_up_days (empty = not stated / null)

Usage:
    python3 scripts/generate_synthetic_notes.py [--seed 42] [--n 120]
"""
import argparse
import csv
import os
import random
from datetime import date, timedelta

SEED = 42
N_NOTES = 120
START = date(2026, 11, 2)

DEPARTMENTS = ["Surgery", "Emergency", "Oncology", "Cardiology", "Orthopedics", "Pediatrics"]
REQUEST_TYPES = [
    "bed_request",
    "discharge_planning",
    "equipment_request",
    "staffing_request",
    "transfer_request",
]
PRIORITIES = ["routine", "urgent", "emergent"]

# Narrative templates per request type. {distractor} is filled with a
# deliberately misleading sentence in ~30% of notes.
SUMMARIES = {
    "bed_request": "Post-operative recovery beds are needed on the unit for incoming cases.",
    "discharge_planning": "Discharge paperwork and transport need coordinating before the end of the day.",
    "equipment_request": "A replacement unit is needed on the ward; the current one is out of service.",
    "staffing_request": "Cover is needed for the upcoming shift rotation on the unit.",
    "transfer_request": "A bed on the receiving unit is needed so the transfer can proceed.",
}
DISTRACTORS = [
    "An unrelated urgent case was discussed at handover earlier today.",
    "The team noted 3 beds were freed yesterday on another unit.",
    "A similar request was reviewed 5 days ago and closed.",
    "Yesterday's emergent case on another ward has already been resolved.",
    "Two beds were requested last week for a different unit.",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--n", type=int, default=N_NOTES)
    ap.add_argument("--out", default="data/synthetic_notes.csv")
    args = ap.parse_args()

    rng = random.Random(args.seed)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)

    rows = []
    for i in range(1, args.n + 1):
        note_id = f"SYN-N{i:03d}"
        patient = f"SYN-P{rng.randint(1, 999):03d}"
        dept = rng.choice(DEPARTMENTS)
        req = rng.choice(REQUEST_TYPES)
        priority = rng.choices(PRIORITIES, weights=[0.55, 0.30, 0.15], k=1)[0]
        # Beds are only stated for bed/transfer requests.
        beds = rng.randint(1, 4) if req in ("bed_request", "transfer_request") else None
        # Follow-up is omitted in ~20% of notes (ground truth null).
        follow_up = None if rng.random() < 0.20 else rng.choice([1, 2, 3, 5, 7])
        day = START + timedelta(days=rng.randint(0, 27))

        lines = [
            f"Ops note {note_id} | {day.isoformat()} 08:00 | Patient {patient}",
            f"Department: {dept}",
            f"Request: {req}",
            f"Priority: {priority}",
        ]
        if beds is not None:
            lines.append(f"Beds needed: {beds}")
        if follow_up is not None:
            lines.append(f"Follow up in {follow_up} days.")
        lines.append(f"Summary: {SUMMARIES[req]}")
        if rng.random() < 0.30:
            lines.append(f"Note: {rng.choice(DISTRACTORS)}")
        rows.append(
            {
                "note_id": note_id,
                "note_text": "\n".join(lines),
                "department": dept.lower(),
                "request_type": req,
                "priority": priority,
                "beds_needed": "" if beds is None else beds,
                "follow_up_days": "" if follow_up is None else follow_up,
            }
        )

    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(
            f,
            fieldnames=["note_id", "note_text", "department", "request_type",
                        "priority", "beds_needed", "follow_up_days"],
        )
        w.writeheader()
        w.writerows(rows)

    n_beds = sum(1 for r in rows if r["beds_needed"] != "")
    n_follow = sum(1 for r in rows if r["follow_up_days"] != "")
    print(f"seed={args.seed}")
    print(f"notes: {len(rows)}")
    print(f"notes with beds_needed stated: {n_beds}")
    print(f"notes with follow_up_days stated: {n_follow}")
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
