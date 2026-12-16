{{
  config(
    materialized='view',
    description='Account health snapshot per account: ARR, segment, CS health score, active-user trend inputs (distinct active days, total events, last active date). Grain: one row per account.'
  )
}}
select
    a.account_id,
    a.account_name,
    a.segment,
    a.region,
    a.industry_subtype,
    a.arr_usd,
    a.cs_health_score,
    coalesce(count(distinct u.event_date), 0) as active_days,
    coalesce(sum(u.event_count), 0) as total_events_90d,
    max(u.event_date) as last_active_date,
    case
        when coalesce(count(distinct u.event_date), 0) = 0 then 'inactive'
        when a.cs_health_score >= 80 and count(distinct u.event_date) >= 45 then 'healthy'
        when a.cs_health_score >= 60 then 'watch'
        else 'at_risk'
    end as health_band
from {{ ref('stg_accounts') }} a
left join {{ ref('int_product_usage_daily') }} u
    on a.account_id = u.account_id
group by 1, 2, 3, 4, 5, 6, 7
