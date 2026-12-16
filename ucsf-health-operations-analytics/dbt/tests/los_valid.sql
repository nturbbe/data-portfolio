-- Length of stay must be >= 1 day and discharge must not precede admit.
select encounter_id, admit_date, discharge_date, length_of_stay_days
from {{ ref('mart_encounter_summary') }}
where length_of_stay_days < 1 or discharge_date < admit_date
