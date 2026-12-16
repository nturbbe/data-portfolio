{% if target.name == 'databricks' %}
select charge_id, encounter_id, charge_type, amount_usd, charge_date
from {{ source('raw', 'charges') }}
{% else %}
select charge_id, encounter_id, charge_type, amount_usd,
       cast(charge_date as date) as charge_date
from read_csv_auto('{{ var("raw_data_path") }}/charges.csv', header=true)
{% endif %}
