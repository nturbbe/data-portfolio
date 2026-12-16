{{ config(materialized='view', description='Fund master. One row per fund. Synthetic.') }}
select
    cast(fund_id as varchar) as fund_id,
    cast(fund_name as varchar) as fund_name,
    cast(fund_type as varchar) as fund_type,
    cast(beginning_balance_usd as double) as beginning_balance_usd
from read_csv_auto('{{ var("raw_data_path") }}/funds.csv', header=true)
