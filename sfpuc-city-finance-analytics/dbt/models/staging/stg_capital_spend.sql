{{ config(materialized='view', description='Monthly capital spend by project. One row per project per active month. Synthetic.') }}
select
    cast(project_id as varchar) as project_id,
    cast(spend_month as varchar) as spend_month,
    cast(spend_amount_usd as double) as spend_amount_usd
from read_csv_auto('{{ var("raw_data_path") }}/capital_spend.csv', header=true)
