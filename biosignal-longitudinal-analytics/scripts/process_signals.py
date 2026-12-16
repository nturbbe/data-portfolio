"""Run the signal-processing + validation pipeline.

Reads data/raw/samples.csv, writes:
  data/processed/samples_clean.csv   (deduplicated, filtered, flagged)
  data/processed/epochs.csv          (30-s epoch features)
  data/processed/validation_summary.csv (per-session validation counts)
  outputs/metrics.json               (measured summary metrics)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from biosignal.processing import epoch_features, process_session, session_validation_summary

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "outputs"
PROCESSED.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)

if __name__ == "__main__":
    samples = pd.read_csv(RAW / "samples.csv")
    subjects = pd.read_csv(RAW / "subjects.csv")
    visits = pd.read_csv(RAW / "visits.csv")
    sessions = pd.read_csv(RAW / "sessions.csv")

    clean_parts, epoch_parts, summaries = [], [], []
    n_dup_total = 0
    for session_id, group in samples.groupby("session_id", sort=True):
        n_dup_total += int(group["ts_s"].duplicated().sum())
        clean = process_session(group)
        clean_parts.append(clean)
        epoch_parts.append(epoch_features(clean))
        summaries.append(session_validation_summary(clean, n_duplicate_ts=int(group["ts_s"].duplicated().sum())))

    clean_df = pd.concat(clean_parts, ignore_index=True)
    epochs_df = pd.concat(epoch_parts, ignore_index=True)
    summary_df = pd.DataFrame(summaries)

    clean_df.to_csv(PROCESSED / "samples_clean.csv", index=False)
    epochs_df.to_csv(PROCESSED / "epochs.csv", index=False)
    summary_df.to_csv(PROCESSED / "validation_summary.csv", index=False)

    metrics = {
        "n_subjects": int(len(subjects)),
        "n_visits_planned": int(len(visits)),
        "n_visits_completed": int((visits["visit_status"] == "completed").sum()),
        "n_visits_missed": int((visits["visit_status"] == "missed").sum()),
        "visit_completeness_pct": round(100 * float((visits["visit_status"] == "completed").mean()), 2),
        "n_sessions": int(len(sessions)),
        "n_raw_sample_rows": int(len(samples)),
        "n_clean_sample_rows": int(len(clean_df)),
        "n_duplicate_timestamps_removed": int(n_dup_total),
        "n_epochs": int(len(epochs_df)),
        "pct_good_samples": round(100 * float((clean_df["signal_quality"] == "good").mean()), 2),
        "pct_dropout_samples": round(100 * float((clean_df["signal_quality"] == "dropout").mean()), 2),
        "pct_artifact_samples": round(100 * float((clean_df["signal_quality"] == "artifact").mean()), 2),
        "pct_flatline_samples": round(100 * float((clean_df["signal_quality"] == "flatline").mean()), 2),
        "n_missing_hr_values": int(clean_df["heart_rate_bpm"].isna().sum()),
        "n_hr_out_of_range": int(summary_df["n_hr_out_of_range"].sum()),
        "n_spo2_out_of_range": int(summary_df["n_spo2_out_of_range"].sum()),
        "n_implausible_jumps": int(summary_df["n_implausible_jumps"].sum()),
        "n_gap_flags": int(summary_df["n_gap_flags"].sum()),
        "n_flatline_flags": int(summary_df["n_flatline_flags"].sum()),
        "mean_hr_bpm": round(float(clean_df["heart_rate_bpm"].mean()), 2),
        "mean_spo2_pct": round(float(clean_df["spo2_pct"].mean()), 2),
        "mean_rmssd_bpm": round(float(epochs_df["rmssd_bpm"].mean()), 2),
        "mean_epoch_pct_good": round(100 * float(epochs_df["pct_good"].mean()), 2),
        "sessions_with_any_gap_flag": int((summary_df["n_gap_flags"] > 0).sum()),
        "sessions_with_any_jump_flag": int((summary_df["n_implausible_jumps"] > 0).sum()),
        "sessions_with_any_flatline_flag": int((summary_df["n_flatline_flags"] > 0).sum()),
    }
    (OUT / "metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))
    print(f"clean rows: {len(clean_df):,}  epochs: {len(epochs_df):,}  sessions: {len(summary_df)}")
