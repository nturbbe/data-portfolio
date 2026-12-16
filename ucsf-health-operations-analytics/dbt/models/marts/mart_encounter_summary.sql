select encounter_id, unit_id, admit_date, discharge_date,
       length_of_stay_days, diagnosis_group, payer_type,
       total_charge_usd, charge_line_count, charge_line_total_usd,
       charge_reconciled, charge_per_day_usd
from {{ ref('int_encounter_charges') }}
