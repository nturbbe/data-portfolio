"""Python equivalent of R/longitudinal_validation.R.

R is not installed in this environment, so the R script itself was
not executed here. This script runs the *same* longitudinal checks
in Python — per-subject visit completeness, per-subject/per-visit
epoch summaries, and a mixed-model-ready tidy table — and writes the
same three outputs the R script would write (with an `r_` prefix in
the filename to show they are the R script's intended outputs,
produced here by the Python equivalent):

  outputs/r_longitudinal_summary.csv
  outputs/r_visit_completeness.csv
  outputs/r_mixed_model_ready.csv
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
OUT.mkdir(parents=True, exist_ok=True)

if __name__ == "__main__":
    subjects = pd.read_csv(ROOT / "data/raw/subjects.csv")
    visits = pd.read_csv(ROOT / "data/raw/visits.csv")
    sessions = pd.read_csv(ROOT / "data/raw/sessions.csv")
    epochs = pd.read_csv(ROOT / "data/processed/epochs.csv")

    # Per-subject visit completeness (3 planned visits each).
    completeness = (
        visits.assign(completed=(visits["visit_status"] == "completed").astype(int))
        .groupby("subject_id")["completed"]
        .sum()
        .rename("n_completed")
        .reset_index()
    )
    completeness["completeness_pct"] = (100 * completeness["n_completed"] / 3).round(1)
    completeness = completeness.merge(subjects, on="subject_id")
    assert (completeness["completeness_pct"] <= 100).all()

    # Per-subject, per-visit epoch summaries.
    epoch_visit = epochs.merge(
        sessions[["session_id", "visit_id", "subject_id"]], on="session_id"
    ).merge(visits[["visit_id", "visit_number", "study_day"]], on="visit_id")
    per_visit = (
        epoch_visit.groupby(["subject_id", "visit_number", "study_day"])[
            ["mean_hr_bpm", "rmssd_bpm", "mean_spo2_pct", "pct_good"]
        ]
        .mean()
        .reset_index()
        .merge(subjects[["subject_id", "study_arm"]], on="subject_id")
        .sort_values(["subject_id", "visit_number"])
    )
    assert per_visit["mean_hr_bpm"].between(30, 200).all()
    assert per_visit["pct_good"].between(0, 1).all()

    # Mixed-model-ready tidy table: one row per subject x completed visit.
    mixed_ready = per_visit[
        ["subject_id", "study_arm", "visit_number", "study_day",
         "mean_hr_bpm", "rmssd_bpm", "mean_spo2_pct", "pct_good"]
    ].sort_values(["subject_id", "study_day"])

    per_visit.to_csv(OUT / "r_longitudinal_summary.csv", index=False)
    completeness.to_csv(OUT / "r_visit_completeness.csv", index=False)
    mixed_ready.to_csv(OUT / "r_mixed_model_ready.csv", index=False)
    print(f"subjects: {len(subjects)}")
    print(f"visits completed: {(visits['visit_status'] == 'completed').sum()} / {len(visits)} "
          f"({100 * (visits['visit_status'] == 'completed').mean():.1f}%)")
    print(f"subjects with all 3 visits: {(completeness['n_completed'] == 3).sum()} / {len(completeness)}")
    print(f"mixed-model-ready rows: {len(mixed_ready)}")
