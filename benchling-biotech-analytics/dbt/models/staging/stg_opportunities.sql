{{
  config(
    materialized='view',
    description='Cleaned synthetic GTM opportunities (Salesforce Opportunity equivalent). One row per opportunity. Flags is_open_stage / is_closed_won drive the GTM mart and pipeline-coverage metric.'
  )
}}
{% if target.type == 'snowflake' %}
select
    opportunity_id,
    account_id,
    opportunity_name,
    stage,
    cast(amount_usd as number) as amount_usd,
    cast(created_date as date) as created_date,
    cast(close_date as date) as close_date,
    owner_name,
    case when stage in ('Prospecting', 'Qualification', 'Proposal', 'Negotiation') then 1 else 0 end as is_open_stage,
    case when stage = 'Closed Won' then 1 else 0 end as is_closed_won,
    case when stage = 'Closed Lost' then 1 else 0 end as is_closed_lost
from {{ source('raw', 'opportunities') }}
{% else %}
select
    cast(opportunity_id as varchar) as opportunity_id,
    cast(account_id as varchar) as account_id,
    cast(opportunity_name as varchar) as opportunity_name,
    cast(stage as varchar) as stage,
    cast(amount_usd as integer) as amount_usd,
    cast(created_date as date) as created_date,
    cast(close_date as date) as close_date,
    cast(owner_name as varchar) as owner_name,
    case when stage in ('Prospecting', 'Qualification', 'Proposal', 'Negotiation') then 1 else 0 end as is_open_stage,
    case when stage = 'Closed Won' then 1 else 0 end as is_closed_won,
    case when stage = 'Closed Lost' then 1 else 0 end as is_closed_lost
from read_csv_auto('{{ var("raw_data_path") }}/opportunities.csv', header=true)
{% endif %}
