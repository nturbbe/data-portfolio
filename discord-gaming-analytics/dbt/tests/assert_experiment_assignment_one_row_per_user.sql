-- Custom data-quality test: exactly one experiment assignment per user.
select user_id, count(*) as assignment_count
from {{ ref('stg_experiment_assignments') }}
group by 1
having count(*) > 1
