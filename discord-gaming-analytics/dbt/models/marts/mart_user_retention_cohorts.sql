{{
  config(
    materialized='table',
    description='Retention by signup-date cohort. retained_d7 = any session 1-7 days after signup; retained_d30 = any session 1-30 days after signup. Grain: one row per signup date.'
  )
}}
with cohort_users as (
    select user_id, signup_date
    from {{ ref('stg_users') }}
),
activity as (
    select
        u.user_id,
        u.signup_date,
        max(case when {{ days_between('u.signup_date', 's.session_date') }} between 1 and 7 then 1 else 0 end) as retained_d7,
        max(case when {{ days_between('u.signup_date', 's.session_date') }} between 1 and 30 then 1 else 0 end) as retained_d30
    from cohort_users as u
    left join {{ ref('stg_sessions') }} as s
        on s.user_id = u.user_id
        and {{ days_between('u.signup_date', 's.session_date') }} between 1 and 30
    group by 1, 2
)
select
    signup_date as cohort_date,
    count(*) as cohort_users,
    sum(retained_d7) as retained_d7_users,
    round(sum(retained_d7) * 1.0 / nullif(count(*), 0), 4) as retention_d7_rate,
    sum(retained_d30) as retained_d30_users,
    round(sum(retained_d30) * 1.0 / nullif(count(*), 0), 4) as retention_d30_rate
from activity
group by 1
order by 1
