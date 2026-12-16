-- No epoch in the cohort mart may have a mean heart rate outside the
-- physiologically plausible range (30-200 bpm).
select session_id, epoch_n, mean_hr_bpm
from {{ ref('mart_cohort_epoch') }}
where mean_hr_bpm < 30 or mean_hr_bpm > 200
