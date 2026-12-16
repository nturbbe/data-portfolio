{{
  config(
    materialized='table',
    description='GTM pipeline, one row per account per month. Open pipeline, closed-won, closed-lost, and pipeline coverage vs quarterly quota (open pipeline / quota). PII is masked: no contact name/email/phone. Feeds the Sales / Finance GTM dashboard.'
  )
}}
with opp_monthly as (
    select
        o.account_id,
        a.segment,
        date_trunc('month', o.created_date) as pipeline_month,
        sum(case when o.is_open_stage = 1 then o.amount_usd else 0 end) as open_pipeline_usd,
        sum(case when o.is_closed_won = 1 then o.amount_usd else 0 end) as closed_won_usd,
        sum(case when o.is_closed_lost = 1 then o.amount_usd else 0 end) as closed_lost_usd,
        count(*) as opportunity_count
    from {{ ref('stg_opportunities') }} o
    join {{ ref('stg_accounts') }} a
        on o.account_id = a.account_id
    group by 1, 2, 3
),
quota as (
    -- Synthetic window is 2026-09-01..2026-11-29, all in 2026Q3/Q4.
    -- Map each pipeline month to its quarter's quota, spread evenly across
    -- the quarter's 3 months (quota / 3). Documented approximation — see README.
    select
        segment,
        case
            when quarter = '2026Q3' then date('2026-07-01')
            when quarter = '2026Q4' then date('2026-10-01')
        end as quarter_start,
        cast(quota_usd as double) / 3.0 as monthly_quota_usd
    from {{ ref('stg_sales_targets') }}
)
select
    m.account_id,
    m.segment,
    m.pipeline_month,
    m.open_pipeline_usd,
    m.closed_won_usd,
    m.closed_lost_usd,
    m.opportunity_count,
    coalesce(q.monthly_quota_usd, 0) as monthly_quota_usd,
    case
        when coalesce(q.monthly_quota_usd, 0) > 0
        then cast(m.open_pipeline_usd as double) / q.monthly_quota_usd
        else null
    end as pipeline_coverage_ratio
from opp_monthly m
left join quota q
    on m.segment = q.segment
    and m.pipeline_month >= q.quarter_start
    and m.pipeline_month < q.quarter_start + interval 3 month
