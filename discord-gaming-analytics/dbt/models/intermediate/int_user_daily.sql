{{
  config(
    materialized='view',
    description='One row per user per day with session activity. Base for engagement and retention marts.'
  )
}}
select
    user_id,
    session_date,
    count(*) as sessions,
    sum(duration_minutes) as total_duration_minutes,
    sum(messages_sent) as total_messages_sent,
    sum(voice_minutes) as total_voice_minutes,
    count(distinct game_id) as distinct_games_played
from {{ ref('stg_sessions') }}
group by 1, 2
