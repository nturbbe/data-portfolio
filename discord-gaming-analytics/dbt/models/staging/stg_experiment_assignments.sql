{{
  config(
    materialized='view',
    description='A/B assignment for game_recommendation_shelf_v1. One row per user.'
  )
}}
{% if target.type == 'bigquery' %}
select
    user_id,
    experiment_name,
    experiment_group,
    cast(assignment_date as date) as assignment_date,
    recommended_game_id
from {{ source('raw', 'experiment_assignments') }}
{% else %}
select
    cast(user_id as varchar) as user_id,
    cast(experiment_name as varchar) as experiment_name,
    cast(experiment_group as varchar) as experiment_group,
    cast(assignment_date as date) as assignment_date,
    cast(recommended_game_id as varchar) as recommended_game_id
from read_csv_auto('{{ var("raw_data_path") }}/experiment_assignments.csv', header=true)
{% endif %}
