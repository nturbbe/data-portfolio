{{
  config(
    materialized='view',
    description='Cleaned synthetic sessions. One row per gaming session.'
  )
}}
{% if target.type == 'bigquery' %}
select
    session_id,
    user_id,
    game_id,
    cast(session_date as date) as session_date,
    cast(session_start_hour as int64) as session_start_hour,
    cast(duration_minutes as int64) as duration_minutes,
    cast(messages_sent as int64) as messages_sent,
    cast(voice_minutes as int64) as voice_minutes,
    device
from {{ source('raw', 'sessions') }}
{% else %}
select
    cast(session_id as varchar) as session_id,
    cast(user_id as varchar) as user_id,
    cast(game_id as varchar) as game_id,
    cast(session_date as date) as session_date,
    cast(session_start_hour as integer) as session_start_hour,
    cast(duration_minutes as integer) as duration_minutes,
    cast(messages_sent as integer) as messages_sent,
    cast(voice_minutes as integer) as voice_minutes,
    cast(device as varchar) as device
from read_csv_auto('{{ var("raw_data_path") }}/sessions.csv', header=true)
{% endif %}
