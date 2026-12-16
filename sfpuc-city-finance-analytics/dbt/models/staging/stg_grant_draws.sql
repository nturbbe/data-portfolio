{{ config(materialized='view', description='Monthly grant draws. One row per grant per draw month. Synthetic.') }}
select
    cast(grant_id as varchar) as grant_id,
    cast(draw_month as varchar) as draw_month,
    cast(draw_amount_usd as double) as draw_amount_usd
from read_csv_auto('{{ var("raw_data_path") }}/grant_draws.csv', header=true)
