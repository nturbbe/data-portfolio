-- Per-subject longitudinal completeness: 3 planned visits each.
select
    subject_id,
    count(*) as n_visits_planned,
    sum(case when visit_status = 'completed' then 1 else 0 end) as n_visits_completed,
    sum(case when visit_status = 'missed' then 1 else 0 end) as n_visits_missed,
    round(
        100.0 * sum(case when visit_status = 'completed' then 1 else 0 end) / count(*),
        1
    ) as completeness_pct,
    max(case when visit_number = 3 and visit_status = 'completed' then 1 else 0 end)
        as completed_final_visit
from {{ ref('stg_visits') }}
group by subject_id
