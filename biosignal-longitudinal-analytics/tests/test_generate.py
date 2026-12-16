"""Tests for the deterministic synthetic generator (biosignal.generate)."""
from biosignal.generate import MISSED_VISITS, generate


def test_generate_is_deterministic():
    a = generate(seed=42)
    b = generate(seed=42)
    for key in a:
        assert a[key].equals(b[key])


def test_cohort_shape_and_planned_visits():
    tables = generate(seed=42)
    assert len(tables["subjects"]) == 40
    assert tables["subjects"]["subject_id"].is_unique
    assert len(tables["visits"]) == 120  # 40 subjects x 3 visits
    assert (tables["visits"]["visit_status"] == "completed").sum() == 112
    assert (tables["visits"]["visit_status"] == "missed").sum() == 8
    assert len(tables["sessions"]) == 112


def test_missed_visits_match_design():
    tables = generate(seed=42)
    missed = tables["visits"][tables["visits"]["visit_status"] == "missed"]
    by_visit = missed.groupby("visit_number")["subject_id"].apply(set).to_dict()
    assert by_visit[2] == {"SUBJ-037", "SUBJ-038"}
    assert by_visit[3] == {f"SUBJ-0{n}" for n in (35, 36, 37, 38, 39, 40)}


def test_samples_have_expected_structure_and_quality_problems():
    tables = generate(seed=42)
    samples = tables["samples"]
    # 112 sessions x 600 samples, plus a few duplicated-timestamp rows
    # (duplicates are per session, so check them on (session_id, ts_s)).
    n_dup = samples.duplicated(subset=["session_id", "ts_s"]).sum()
    assert len(samples) == 112 * 600 + n_dup
    assert n_dup > 0
    assert set(samples["signal_quality"].unique()) <= {"good", "artifact", "dropout", "flatline"}
    assert (samples["signal_quality"] == "dropout").sum() > 0
    assert (samples["signal_quality"] == "artifact").sum() > 0
    # Dropout rows carry missing values; good rows do not.
    dropout = samples[samples["signal_quality"] == "dropout"]
    assert dropout["heart_rate_bpm"].isna().all()
    good = samples[samples["signal_quality"] == "good"]
    assert good["heart_rate_bpm"].notna().all()
    # No real identifiers: synthetic IDs only, no names or dates.
    assert not any(c in samples.columns for c in ("name", "dob", "date_of_birth", "mrn"))
    assert tables["subjects"]["subject_id"].str.startswith("SUBJ-").all()
