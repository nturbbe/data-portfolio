{{
  config(
    materialized='table',
    description='Game performance over the full 90-day window. Grain: one row per game.'
  )
}}
select
    g.game_id,
    g.game_name,
    g.genre,
    g.publisher,
    g.is_free_to_play,
    count(*) as total_sessions,
    count(distinct s.user_id) as distinct_users,
    sum(s.duration_minutes) as total_duration_minutes,
    round(avg(s.duration_minutes), 2) as avg_session_minutes,
    sum(s.messages_sent) as total_messages_sent,
    sum(s.voice_minutes) as total_voice_minutes
from {{ ref('stg_sessions') }} as s
left join {{ ref('stg_games') }} as g
    on s.game_id = g.game_id
group by 1, 2, 3, 4, 5
order by total_sessions desc
