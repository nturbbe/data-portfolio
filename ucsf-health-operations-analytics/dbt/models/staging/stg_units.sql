{% if target.name == 'databricks' %}
select unit_id, unit_name, unit_type, licensed_beds
from {{ source('raw', 'units') }}
{% else %}
select unit_id, unit_name, unit_type, licensed_beds
from read_csv_auto('{{ var("raw_data_path") }}/units.csv', header=true)
{% endif %}
