{% if target.name == 'databricks' %}
select encounter_id, unit_id, admit_date, discharge_date,
       length_of_stay_days, diagnosis_group, payer_type, total_charge_usd
from {{ source('raw', 'encounters') }}
{% else %}
select encounter_id, unit_id, cast(admit_date as date) as admit_date,
       cast(discharge_date as date) as discharge_date,
       length_of_stay_days, diagnosis_group, payer_type, total_charge_usd
from read_csv_auto('{{ var("raw_data_path") }}/encounters.csv', header=true)
{% endif %}
