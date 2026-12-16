-- Per-session signal quality, joining epoch features to validation flags.
select
    s.session_id,
    s.subject_id,
    s.visit_id,
    e.n_epochs,
    e.total_samples,
    e.total_missing,
    e.mean_pct_good,
    e.mean_rmssd_bpm,
    v.n_hr_out_of_range,
    v.n_spo2_out_of_range,
    v.n_implausible_jumps,
    v.n_duplicate_ts,
    v.n_gap_flags,
    v.n_flatline_flags,
    case
        when e.mean_pct_good >= 0.95 then 'high'
        when e.mean_pct_good >= 0.90 then 'acceptable'
        else 'review'
    end as quality_band
from {{ ref('stg_sessions') }} as s
left join (
    select
        session_id,
        count(*) as n_epochs,
        sum(n_samples) as total_samples,
        sum(n_missing) as total_missing,
        avg(pct_good) as mean_pct_good,
        avg(rmssd_bpm) as mean_rmssd_bpm
    from {{ ref('stg_epochs') }}
    group by session_id
) as e on s.session_id = e.session_id
left join {{ ref('stg_validation_summary') }} as v
    on s.session_id = v.session_id
