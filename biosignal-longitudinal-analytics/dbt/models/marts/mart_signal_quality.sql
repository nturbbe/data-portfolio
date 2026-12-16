-- Session-level signal-quality mart: one row per session.
select
    session_id,
    subject_id,
    visit_id,
    n_epochs,
    total_samples,
    total_missing,
    mean_pct_good,
    mean_rmssd_bpm,
    n_hr_out_of_range,
    n_spo2_out_of_range,
    n_implausible_jumps,
    n_duplicate_ts,
    n_gap_flags,
    n_flatline_flags,
    quality_band
from {{ ref('int_session_quality') }}
