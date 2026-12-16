{{
  config(
    materialized='table',
    description='Product adoption, one row per day. DAU, events, experiments created/completed, AI invocations and AI accept rate. Feeds the Product adoption dashboard and the WAU / experiment-throughput metrics.'
  )
}}
select
    event_date,
    count(distinct account_id) as active_accounts,
    sum(active_users) as dau,
    sum(event_count) as total_events,
    sum(experiments_created) as experiments_created,
    sum(experiments_completed) as experiments_completed,
    sum(ai_events) as ai_events,
    sum(ai_accepted) as ai_accepted,
    sum(ai_rejected) as ai_rejected,
    case
        when sum(ai_accepted) + sum(ai_rejected) > 0
        then cast(sum(ai_accepted) as double) / (sum(ai_accepted) + sum(ai_rejected))
        else null
    end as ai_accept_rate
from {{ ref('int_product_usage_daily') }}
group by 1
