-- pct_good is a proportion: it must stay within [0, 1] in every epoch.
select session_id, epoch_n, pct_good
from {{ ref('mart_cohort_epoch') }}
where pct_good < 0 or pct_good > 1
