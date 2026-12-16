"""Deterministic synthetic biosignal generator (seed 42).

Design
------
- 40 fictional subjects (SUBJ-001 .. SUBJ-040), synthetic IDs only.
  No names, no dates of birth, no calendar dates — study time is
  relative (study_day 0 / 90 / 180).
- 3 planned visits per subject. A few visits are missed on purpose so
  longitudinal completeness is something real to measure:
  visit 2 missed for SUBJ-037, SUBJ-038; visit 3 missed for
  SUBJ-035 .. SUBJ-040. Expected sessions: 40 + 38 + 34 = 112.
- Each completed visit = one 10-minute session, 1 Hz sampling
  (600 samples), heart-rate (bpm) and SpO2 (%) waveforms.
- Deliberate data-quality problems, all flagged in `signal_quality`:
  single-sample spikes, dropout segments (NaN), and flatline
  segments in ~30% of sessions. A few sessions also carry duplicated
  timestamps (extra rows) so duplicate detection has something to find.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SEED = 42
N_SUBJECTS = 40
SESSION_SECONDS = 600
SAMPLING_HZ = 1
EPOCH_SECONDS = 30

VISIT_DAYS = {1: 0, 2: 90, 3: 180}
# (visit_number, subject numbers) that miss that visit, by design.
MISSED_VISITS = {2: {37, 38}, 3: {35, 36, 37, 38, 39, 40}}


def generate(seed: int = SEED):
    rng = np.random.default_rng(seed)

    subjects = []
    for i in range(1, N_SUBJECTS + 1):
        subjects.append(
            {
                "subject_id": f"SUBJ-{i:03d}",
                "sex": rng.choice(["F", "M"]),
                "age_group": rng.choice(["20-29", "30-39", "40-49", "50-59", "60-69"]),
                "study_arm": rng.choice(["control", "intervention"]),
            }
        )
    subjects_df = pd.DataFrame(subjects)

    visits, sessions, sample_rows = [], [], []
    for subj in subjects:
        sid = subj["subject_id"]
        subj_n = int(sid.split("-")[1])
        base_hr = float(rng.uniform(62, 82))
        base_spo2 = float(rng.uniform(96.5, 98.5))
        for visit_no in (1, 2, 3):
            status = "missed" if subj_n in MISSED_VISITS.get(visit_no, set()) else "completed"
            visit_id = f"{sid}-V{visit_no}"
            visits.append(
                {
                    "visit_id": visit_id,
                    "subject_id": sid,
                    "visit_number": visit_no,
                    "study_day": VISIT_DAYS[visit_no],
                    "visit_status": status,
                }
            )
            if status != "completed":
                continue
            session_id = f"{visit_id}-S1"
            sessions.append(
                {
                    "session_id": session_id,
                    "visit_id": visit_id,
                    "subject_id": sid,
                    "duration_s": SESSION_SECONDS,
                    "sampling_hz": SAMPLING_HZ,
                    "device": "SYNTH-PPG-01",
                }
            )
            t = np.arange(SESSION_SECONDS, dtype=float)
            # Slow sinusoidal drift + noise: a plausible resting waveform.
            hr = (
                base_hr
                + 3.0 * np.sin(2 * np.pi * t / 120.0)
                + 1.5 * np.sin(2 * np.pi * t / 47.0 + 1.0)
                + rng.normal(0, 2.5, SESSION_SECONDS)
            )
            spo2 = base_spo2 + 0.4 * np.sin(2 * np.pi * t / 180.0) + rng.normal(0, 0.6, SESSION_SECONDS)
            spo2 = np.clip(spo2, 90.0, 100.0)
            quality = np.array(["good"] * SESSION_SECONDS, dtype=object)

            # 3 single-sample spikes (implausible jumps).
            for idx in rng.choice(SESSION_SECONDS, size=3, replace=False):
                hr[idx] += float(rng.uniform(35, 50))
                quality[idx] = "artifact"
            # 1 dropout segment, 8-20 s of missing data.
            drop_start = int(rng.integers(50, 500))
            drop_len = int(rng.integers(8, 21))
            hr[drop_start : drop_start + drop_len] = np.nan
            spo2[drop_start : drop_start + drop_len] = np.nan
            quality[drop_start : drop_start + drop_len] = "dropout"
            # Flatline segment in ~30% of sessions.
            if rng.random() < 0.30:
                flat_start = int(rng.integers(50, 500))
                flat_len = 12
                hr[flat_start : flat_start + flat_len] = hr[flat_start - 1]
                quality[flat_start : flat_start + flat_len] = "flatline"

            for j in range(SESSION_SECONDS):
                sample_rows.append(
                    {
                        "session_id": session_id,
                        "ts_s": j,
                        "heart_rate_bpm": None if np.isnan(hr[j]) else round(float(hr[j]), 2),
                        "spo2_pct": None if np.isnan(spo2[j]) else round(float(spo2[j]), 2),
                        "signal_quality": quality[j],
                    }
                )
            # Duplicated timestamps in ~10% of sessions (3 duplicated rows).
            if rng.random() < 0.10:
                dup_idx = rng.choice(SESSION_SECONDS, size=3, replace=False)
                for j in sorted(dup_idx):
                    row = dict(sample_rows[-SESSION_SECONDS + int(j)])
                    sample_rows.append(row)

    samples_df = pd.DataFrame(sample_rows)
    visits_df = pd.DataFrame(visits)
    sessions_df = pd.DataFrame(sessions)
    return {
        "subjects": subjects_df,
        "visits": visits_df,
        "sessions": sessions_df,
        "samples": samples_df,
    }
