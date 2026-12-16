{{
  config(
    materialized='table',
    description='A/B results for game_recommendation_shelf_v1. Conversion = played the recommended game at least once in the 14 days after assignment (2026-10-15). Grain: one row per experiment group. All data is synthetic — the lift is generated, not real.'
  )
}}
with assigned as (
    select
        user_id,
        experiment_group,
        assignment_date,
        recommended_game_id
    from {{ ref('stg_experiment_assignments') }}
),
converted as (
    select
        a.user_id,
        a.experiment_group,
        max(case when s.game_id = a.recommended_game_id then 1 else 0 end) as converted,
        count(*) as sessions_in_window,
        coalesce(sum(s.duration_minutes), 0) as duration_in_window
    from assigned as a
    left join {{ ref('stg_sessions') }} as s
        on s.user_id = a.user_id
        and {{ days_between('a.assignment_date', 's.session_date') }} between 0 and 13
    group by 1, 2
)
select
    experiment_group,
    count(*) as users_assigned,
    sum(converted) as users_converted,
    round(
        sum(converted) * 1.0 / nullif(count(*), 0), 4
    ) as conversion_rate,
    round(avg(sessions_in_window), 2) as avg_sessions_per_user_14d,
    round(avg(duration_in_window), 2) as avg_duration_minutes_per_user_14d
from converted
group by 1
order by 1
