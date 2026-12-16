{% if target.name == 'databricks' %}
select staff_date, unit_id, role, staff_count, scheduled_hours,
       worked_hours, overtime_hours, agency_hours
from {{ source('raw', 'staffing_daily') }}
{% else %}
select cast(staff_date as date) as staff_date, unit_id, role, staff_count,
       scheduled_hours, worked_hours, overtime_hours, agency_hours
from read_csv_auto('{{ var("raw_data_path") }}/staffing_daily.csv', header=true)
{% endif %}
