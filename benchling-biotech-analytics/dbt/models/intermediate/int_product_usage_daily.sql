{{
  config(
    materialized='view',
    description='Daily product usage per account: events, distinct users, experiments created/completed, AI invocations and AI accept rate. Grain: one row per account per day.'
  )
}}
select
    event_date,
    account_id,
    count(*) as event_count,
    count(distinct user_id) as active_users,
    sum(is_experiment_created) as experiments_created,
    sum(is_experiment_completed) as experiments_completed,
    sum(is_ai_event) as ai_events,
    sum(is_ai_accepted) as ai_accepted,
    sum(is_ai_rejected) as ai_rejected
from {{ ref('stg_product_events') }}
group by 1, 2
