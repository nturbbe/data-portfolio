{{
  config(
    materialized='view',
    description='Cleaned synthetic accounts (Salesforce Account equivalent). One row per account. PII columns (primary_contact_name/email/phone) are retained here for staging only and masked in marts — see docs/governance.md.'
  )
}}
{% if target.type == 'snowflake' %}
select
    account_id,
    account_name,
    segment,
    region,
    industry_subtype,
    cast(arr_usd as number) as arr_usd,
    cast(cs_health_score as number) as cs_health_score,
    primary_contact_name,
    primary_contact_email,
    primary_contact_phone,
    cast(created_date as date) as created_date
from {{ source('raw', 'accounts') }}
{% else %}
select
    cast(account_id as varchar) as account_id,
    cast(account_name as varchar) as account_name,
    cast(segment as varchar) as segment,
    cast(region as varchar) as region,
    cast(industry_subtype as varchar) as industry_subtype,
    cast(arr_usd as integer) as arr_usd,
    cast(cs_health_score as integer) as cs_health_score,
    cast(primary_contact_name as varchar) as primary_contact_name,
    cast(primary_contact_email as varchar) as primary_contact_email,
    cast(primary_contact_phone as varchar) as primary_contact_phone,
    cast(created_date as date) as created_date
from read_csv_auto('{{ var("raw_data_path") }}/accounts.csv', header=true)
{% endif %}
