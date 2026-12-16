{{ config(materialized='view', description='Grants. One row per grant. Grantors are fictional. Synthetic.') }}
select
    cast(grant_id as varchar) as grant_id,
    cast(grant_name as varchar) as grant_name,
    cast(grantor as varchar) as grantor,
    cast(fund_id as varchar) as fund_id,
    cast(award_amount_usd as double) as award_amount_usd,
    cast(start_month as varchar) as start_month,
    cast(end_month as varchar) as end_month,
    cast(status as varchar) as status
from read_csv_auto('{{ var("raw_data_path") }}/grants.csv', header=true)
