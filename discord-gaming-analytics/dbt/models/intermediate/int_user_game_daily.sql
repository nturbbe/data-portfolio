{{
  config(
    materialized='view',
    description='One row per user, game and day. Base for game-performance and experiment marts.'
  )
}}
select
    user_id,
    game_id,
    session_date,
    count(*) as sessions,
    sum(duration_minutes) as total_duration_minutes,
    sum(messages_sent) as total_messages_sent,
    sum(voice_minutes) as total_voice_minutes
from {{ ref('stg_sessions') }}
group by 1, 2, 3
