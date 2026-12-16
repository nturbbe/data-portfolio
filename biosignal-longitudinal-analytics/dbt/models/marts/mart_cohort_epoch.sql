-- Cohort epoch mart: one row per session x 30-s epoch, with subject,
-- visit and study-arm context. Grain: (session_id, epoch_n).
select
    e.session_id,
    e.epoch_n,
    e.epoch_start_s,
    s.subject_id,
    v.visit_number,
    v.study_day,
    subj.study_arm,
    subj.sex,
    subj.age_group,
    e.n_samples,
    e.n_missing,
    e.n_artifact,
    e.n_dropout,
    e.n_flatline,
    e.pct_good,
    e.mean_hr_bpm,
    e.sd_hr_bpm,
    e.mean_hr_filtered_bpm,
    e.rmssd_bpm,
    e.mean_spo2_pct,
    e.min_spo2_pct,
    e.n_gap_flags,
    e.n_jump_flags
from {{ ref('stg_epochs') }} as e
join {{ ref('stg_sessions') }} as s on e.session_id = s.session_id
join {{ ref('stg_visits') }} as v on s.visit_id = v.visit_id
join {{ ref('stg_subjects') }} as subj on s.subject_id = subj.subject_id
