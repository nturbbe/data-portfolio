{{
  config(
    materialized='view',
    description='Cleaned synthetic users. One row per user. PII (user_name, user_email) retained in staging only, masked in marts.'
  )
}}
{% if target.type == 'snowflake' %}
select
    user_id,
    account_id,
    user_name,
    user_email,
    role,
    cast(created_date as date) as created_date
from {{ source('raw', 'users') }}
{% else %}
select
    cast(user_id as varchar) as user_id,
    cast(account_id as varchar) as account_id,
    cast(user_name as varchar) as user_name,
    cast(user_email as varchar) as user_email,
    cast(role as varchar) as role,
    cast(created_date as date) as created_date
from read_csv_auto('{{ var("raw_data_path") }}/users.csv', header=true)
{% endif %}
