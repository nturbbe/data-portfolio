-- Subject x visit longitudinal mart: one row per subject per completed
-- visit, the grain a mixed-effects / longitudinal analysis consumes.
select
    s.subject_id,
    v.visit_number,
    v.study_day,
    subj.study_arm,
    count(distinct e.session_id) as n_sessions,
    count(*) as n_epochs,
    avg(e.mean_hr_bpm) as mean_hr_bpm,
    avg(e.rmssd_bpm) as mean_rmssd_bpm,
    avg(e.mean_spo2_pct) as mean_spo2_pct,
    min(e.min_spo2_pct) as min_spo2_pct,
    avg(e.pct_good) as mean_pct_good,
    sum(e.n_missing) as total_missing_samples,
    sum(e.n_jump_flags) as total_jump_flags
from {{ ref('stg_epochs') }} as e
join {{ ref('stg_sessions') }} as s on e.session_id = s.session_id
join {{ ref('stg_visits') }} as v on s.visit_id = v.visit_id
join {{ ref('stg_subjects') }} as subj on s.subject_id = subj.subject_id
group by s.subject_id, v.visit_number, v.study_day, subj.study_arm
