"""Signal processing + validation for synthetic biosignals.

Pure functions (easy to unit-test) plus a session-level pipeline:

- deduplicate timestamps (keep first), sort by time
- linear interpolation over short gaps, then a 5-point median filter
  and a 5-second centred rolling mean (the "filtered" heart rate)
- per-30-second-epoch features: mean / SD heart rate, RMSSD-like
  successive-difference variability, mean / min SpO2, % good samples
- validation rules: range checks, implausible jumps, duplicate
  timestamps, gaps, flatlines
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.signal import medfilt

HR_LO, HR_HI = 30.0, 200.0
SPO2_LO, SPO2_HI = 70.0, 100.0
JUMP_THRESHOLD_BPM = 30.0
EPOCH_SECONDS = 30


def rmssd(values) -> float:
    """Root-mean-square of successive differences (HRV-like feature)."""
    v = np.asarray(values, dtype=float)
    v = v[~np.isnan(v)]
    if len(v) < 2:
        return float("nan")
    return float(np.sqrt(np.mean(np.diff(v) ** 2)))


def check_range(values, lo: float, hi: float) -> pd.Series:
    """Boolean mask: True where the value is out of range (NaN = False)."""
    s = pd.Series(values, dtype=float)
    return ((s < lo) | (s > hi)).fillna(False)


def detect_jumps(values, threshold: float = JUMP_THRESHOLD_BPM) -> pd.Series:
    """True at sample i where |x[i] - x[i-1]| > threshold."""
    s = pd.Series(values, dtype=float)
    return s.diff().abs().gt(threshold).fillna(False)


def detect_duplicates(timestamps) -> pd.Series:
    return pd.Series(timestamps).duplicated(keep="first")


def detect_gaps(timestamps, expected_dt: float = 1.0, max_gap: float = 5.0) -> pd.Series:
    """True at the sample *after* a gap larger than max_gap seconds."""
    s = pd.Series(timestamps, dtype=float)
    return s.diff().gt(max_gap).fillna(False)


def detect_flatline(values, window: int = 10) -> pd.Series:
    """True where a rolling window of `window` samples is perfectly flat."""
    s = pd.Series(values, dtype=float)
    rolling_std = s.rolling(window, min_periods=window).std()
    flat = rolling_std.eq(0.0).fillna(False)
    return flat


def _median_filter(hr: pd.Series) -> pd.Series:
    """Interpolate over NaNs, then a 5-point median filter (no smoothing)."""
    interp = hr.interpolate(limit_direction="both")
    if len(interp) >= 5:
        return pd.Series(medfilt(interp.to_numpy(), kernel_size=5), index=hr.index)
    return interp


def filter_heart_rate(hr: pd.Series) -> pd.Series:
    """Median filter, then a 5-s rolling mean (the smoothed heart rate)."""
    return _median_filter(hr).rolling(5, center=True, min_periods=1).mean()


def process_session(session_df: pd.DataFrame) -> pd.DataFrame:
    """Clean one session: dedupe, sort, add filtered HR + per-sample flags."""
    df = session_df.sort_values("ts_s").reset_index(drop=True).copy()
    df["is_duplicate_ts"] = detect_duplicates(df["ts_s"].to_numpy())
    df = df.loc[~df["is_duplicate_ts"]].copy()
    df["hr_medfilt_bpm"] = _median_filter(df["heart_rate_bpm"].astype(float))
    df["hr_filtered_bpm"] = filter_heart_rate(df["heart_rate_bpm"].astype(float))
    df["flag_hr_out_of_range"] = check_range(df["heart_rate_bpm"], HR_LO, HR_HI)
    df["flag_spo2_out_of_range"] = check_range(df["spo2_pct"], SPO2_LO, SPO2_HI)
    df["flag_implausible_jump"] = detect_jumps(df["heart_rate_bpm"])
    df["flag_gap_after"] = detect_gaps(df["ts_s"].to_numpy())
    df["flag_flatline"] = detect_flatline(df["heart_rate_bpm"])
    return df.reset_index(drop=True)


def epoch_features(clean_df: pd.DataFrame, epoch_seconds: int = EPOCH_SECONDS) -> pd.DataFrame:
    """30-second epoch grain: one row per session per epoch."""
    df = clean_df.copy()
    df["epoch_n"] = (df["ts_s"] // epoch_seconds).astype(int)
    rows = []
    for (session_id, epoch_n), g in df.groupby(["session_id", "epoch_n"]):
        rows.append(
            {
                "session_id": session_id,
                "epoch_n": int(epoch_n),
                "epoch_start_s": int(epoch_n * epoch_seconds),
                "n_samples": int(len(g)),
                "n_missing": int(g["heart_rate_bpm"].isna().sum()),
                "n_artifact": int((g["signal_quality"] == "artifact").sum()),
                "n_dropout": int((g["signal_quality"] == "dropout").sum()),
                "n_flatline": int((g["signal_quality"] == "flatline").sum()),
                "pct_good": round(float((g["signal_quality"] == "good").mean()), 4),
                "mean_hr_bpm": round(float(g["heart_rate_bpm"].mean()), 2),
                "sd_hr_bpm": round(float(g["heart_rate_bpm"].std()), 2),
                "mean_hr_filtered_bpm": round(float(g["hr_filtered_bpm"].mean()), 2),
                # RMSSD is computed on the median-filtered series, not the
                # rolling-mean-smoothed one: the 5-s rolling mean would
                # suppress the successive differences RMSSD measures.
                "rmssd_bpm": round(rmssd(g["hr_medfilt_bpm"].to_numpy()), 2),
                "mean_spo2_pct": round(float(g["spo2_pct"].mean()), 2),
                "min_spo2_pct": round(float(g["spo2_pct"].min()), 2),
                "n_gap_flags": int(g["flag_gap_after"].sum()),
                "n_jump_flags": int(g["flag_implausible_jump"].sum()),
            }
        )
    return pd.DataFrame(rows).sort_values(["session_id", "epoch_n"]).reset_index(drop=True)


def session_validation_summary(clean_df: pd.DataFrame, n_duplicate_ts: int = 0) -> dict:
    """Per-session validation counts (one row of the summary table).

    `n_duplicate_ts` is passed in by the caller: duplicates are removed
    in `process_session`, so the cleaned frame itself no longer shows
    them — counting them from the cleaned frame would always give 0.
    """
    return {
        "session_id": clean_df["session_id"].iloc[0],
        "n_samples": int(len(clean_df)),
        "n_missing": int(clean_df["heart_rate_bpm"].isna().sum()),
        "n_hr_out_of_range": int(clean_df["flag_hr_out_of_range"].sum()),
        "n_spo2_out_of_range": int(clean_df["flag_spo2_out_of_range"].sum()),
        "n_implausible_jumps": int(clean_df["flag_implausible_jump"].sum()),
        "n_duplicate_ts": int(n_duplicate_ts),
        "n_gap_flags": int(clean_df["flag_gap_after"].sum()),
        "n_flatline_flags": int(clean_df["flag_flatline"].sum()),
        "pct_good": round(float((clean_df["signal_quality"] == "good").mean()), 4),
    }
