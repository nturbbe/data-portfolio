{{
  config(
    materialized='view',
    description='Cleaned synthetic users. One row per user.'
  )
}}
{#-
  BigQuery (prod): read from the raw source.
  DuckDB (dev): read the synthetic CSV directly. This is the documented
  local-run adaptation — the BigQuery path is the primary one.
-#}
{% if target.type == 'bigquery' %}
select
    user_id,
    cast(signup_date as date) as signup_date,
    country,
    age_group,
    platform,
    experiment_group,
    recommended_game_id
from {{ source('raw', 'users') }}
{% else %}
select
    cast(user_id as varchar) as user_id,
    cast(signup_date as date) as signup_date,
    cast(country as varchar) as country,
    cast(age_group as varchar) as age_group,
    cast(platform as varchar) as platform,
    cast(experiment_group as varchar) as experiment_group,
    cast(recommended_game_id as varchar) as recommended_game_id
from read_csv_auto('{{ var("raw_data_path") }}/users.csv', header=true)
{% endif %}
