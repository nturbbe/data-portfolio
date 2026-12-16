-- Encounters joined to their charge lines, with reconciliation flag.
-- Mirrors scripts/spark_pipeline.py build_encounter_summary logic.
select
    e.encounter_id,
    e.unit_id,
    e.admit_date,
    e.discharge_date,
    e.length_of_stay_days,
    e.diagnosis_group,
    e.payer_type,
    e.total_charge_usd,
    count(ch.charge_id) as charge_line_count,
    coalesce(round(sum(ch.amount_usd), 2), 0) as charge_line_total_usd,
    abs(coalesce(round(sum(ch.amount_usd), 2), 0)
        - e.total_charge_usd) <= 1.0 as charge_reconciled,
    round(e.total_charge_usd / e.length_of_stay_days, 2)
        as charge_per_day_usd
from {{ ref('stg_encounters') }} e
left join {{ ref('stg_charges') }} ch
    on ch.encounter_id = e.encounter_id
group by e.encounter_id, e.unit_id, e.admit_date, e.discharge_date,
         e.length_of_stay_days, e.diagnosis_group, e.payer_type,
         e.total_charge_usd
