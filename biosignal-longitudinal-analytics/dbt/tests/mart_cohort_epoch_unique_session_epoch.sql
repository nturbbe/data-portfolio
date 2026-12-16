-- The cohort epoch mart must have exactly one row per (session, epoch).
select session_id, epoch_n, count(*) as n_rows
from {{ ref('mart_cohort_epoch') }}
group by session_id, epoch_n
having count(*) > 1
