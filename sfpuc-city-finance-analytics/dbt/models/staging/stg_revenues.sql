{{ config(materialized='view', description='Monthly revenues by fund. One row per fund per month. Synthetic.') }}
select
    cast(fund_id as varchar) as fund_id,
    cast(revenue_month as varchar) as revenue_month,
    cast(revenue_amount_usd as double) as revenue_amount_usd,
    cast(revenue_source as varchar) as revenue_source
from read_csv_auto('{{ var("raw_data_path") }}/revenues.csv', header=true)
