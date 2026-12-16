{{
  config(
    materialized='view',
    description='Quarterly quota targets by segment (Finance-owned). One row per segment per quarter.'
  )
}}
{% if target.type == 'snowflake' %}
select
    segment,
    quarter,
    cast(quota_usd as number) as quota_usd
from {{ source('raw', 'sales_targets') }}
{% else %}
select
    cast(segment as varchar) as segment,
    cast(quarter as varchar) as quarter,
    cast(quota_usd as integer) as quota_usd
from read_csv_auto('{{ var("raw_data_path") }}/sales_targets.csv', header=true)
{% endif %}
