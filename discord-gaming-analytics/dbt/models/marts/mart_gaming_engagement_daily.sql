{{
  config(
    materialized='table',
    description='Daily gaming engagement: DAU, sessions, minutes, messages, voice. Grain: one row per day.'
  )
}}
select
    session_date,
    count(distinct user_id) as dau,
    sum(sessions) as sessions,
    sum(total_duration_minutes) as total_duration_minutes,
    round(avg(total_duration_minutes), 2) as avg_duration_minutes_per_user,
    sum(total_messages_sent) as total_messages_sent,
    sum(total_voice_minutes) as total_voice_minutes,
    round(
        sum(total_duration_minutes) * 1.0 / nullif(sum(sessions), 0), 2
    ) as avg_session_minutes
from {{ ref('int_user_daily') }}
group by 1
order by 1
