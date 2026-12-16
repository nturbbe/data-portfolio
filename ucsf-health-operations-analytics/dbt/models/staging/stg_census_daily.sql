{% if target.name == 'databricks' %}
select census_date, unit_id, licensed_beds, census, occupancy_rate,
       admissions, discharges, available_beds
from {{ source('raw', 'census_daily') }}
{% else %}
select cast(census_date as date) as census_date, unit_id,
       licensed_beds, census, occupancy_rate, admissions, discharges,
       available_beds
from read_csv_auto('{{ var("raw_data_path") }}/census_daily.csv', header=true)
{% endif %}
