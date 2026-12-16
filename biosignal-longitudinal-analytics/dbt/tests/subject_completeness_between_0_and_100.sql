-- Longitudinal completeness is a percentage of 3 planned visits.
select subject_id, completeness_pct
from {{ ref('int_subject_visit_completeness') }}
where completeness_pct < 0 or completeness_pct > 100
