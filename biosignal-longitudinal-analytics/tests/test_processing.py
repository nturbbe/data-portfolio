"""Tests for signal processing + validation (biosignal.processing)."""
import numpy as np
import pandas as pd

from biosignal.processing import (
    check_range,
    detect_duplicates,
    detect_flatline,
    detect_gaps,
    detect_jumps,
    epoch_features,
    filter_heart_rate,
    process_session,
    rmssd,
)


def test_rmssd_known_series():
    # diffs are all 2 -> RMSSD = 2.0
    assert rmssd([70, 72, 70, 72, 70]) == 2.0
    assert np.isnan(rmssd([70]))
    assert np.isnan(rmssd([]))


def test_check_range_flags_only_out_of_range():
    flags = check_range([29, 30, 100, 200, 201, None], 30, 200)
    assert list(flags) == [True, False, False, False, True, False]


def test_detect_jumps_threshold_30():
    flags = detect_jumps([70, 71, 105, 104, 60])
    assert list(flags) == [False, False, True, False, True]


def test_detect_duplicates_marks_second_occurrence_only():
    flags = detect_duplicates([0, 1, 1, 2, 2, 2])
    assert list(flags) == [False, False, True, False, True, True]


def test_detect_gaps_after_5s():
    flags = detect_gaps([0, 1, 2, 9, 10, 11])
    assert list(flags) == [False, False, False, True, False, False]


def test_detect_flatline_constant_run():
    flags = detect_flatline([70, 71, 72, 80, 80, 80, 80, 80, 80, 80, 80, 80, 80, 81])
    # rolling 10-sample std is 0 only once the window is fully inside the run
    assert flags.sum() >= 1
    assert not flags.iloc[0]
    assert flags.iloc[12]  # deep inside the flat run


def test_filter_heart_rate_removes_single_spike():
    hr = pd.Series([70.0] * 20)
    hr.iloc[10] = 120.0  # single-sample spike
    filtered = filter_heart_rate(hr)
    assert abs(filtered.iloc[10] - 70.0) < 5.0
    assert len(filtered) == 20


def _session_df():
    return pd.DataFrame(
        {
            "session_id": ["S1"] * 60,
            "ts_s": list(range(60)),
            "heart_rate_bpm": [70.0 + (i % 3) for i in range(60)],
            "spo2_pct": [98.0] * 60,
            "signal_quality": ["good"] * 60,
        }
    )


def test_process_session_dedupes_and_flags():
    df = _session_df()
    df = pd.concat([df, df.iloc[[5]]], ignore_index=True)  # duplicate ts_s=5
    df.loc[10, "heart_rate_bpm"] = 150.0  # implausible jump
    clean = process_session(df)
    assert len(clean) == 60  # duplicate removed
    assert clean["ts_s"].is_unique
    assert clean["flag_implausible_jump"].sum() >= 1
    assert "hr_filtered_bpm" in clean.columns


def test_epoch_features_30s_grain():
    clean = process_session(_session_df())
    epochs = epoch_features(clean)
    assert len(epochs) == 2  # 60 s / 30 s
    assert set(epochs["epoch_n"]) == {0, 1}
    assert (epochs["n_samples"] == 30).all()
    assert (epochs["pct_good"] == 1.0).all()
    assert epochs["mean_hr_bpm"].between(30, 200).all()
