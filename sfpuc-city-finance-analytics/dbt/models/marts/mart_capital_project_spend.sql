{{ config(materialized='table', description='Capital improvement project spend tracking: budget, spent to date, remaining, percent spent, status flag. Grain: one row per project.') }}
with spent as (
    select project_id, sum(spend_amount_usd) as spent_to_date_usd
    from {{ ref('stg_capital_spend') }}
    group by 1
)
select
    p.project_id,
    p.project_name,
    p.department_code,
    p.fund_id,
    p.total_budget_usd,
    coalesce(s.spent_to_date_usd, 0) as spent_to_date_usd,
    p.total_budget_usd - coalesce(s.spent_to_date_usd, 0) as remaining_usd,
    case
        when p.total_budget_usd > 0
        then coalesce(s.spent_to_date_usd, 0) / p.total_budget_usd
        else null
    end as pct_spent,
    p.status as project_status,
    case
        when coalesce(s.spent_to_date_usd, 0) > p.total_budget_usd then 'OVER_BUDGET'
        when p.status = 'complete' then 'COMPLETE'
        when coalesce(s.spent_to_date_usd, 0) / nullif(p.total_budget_usd, 0) > 0.90 then 'AT_RISK'
        else 'ON_TRACK'
    end as spend_flag
from {{ ref('stg_capital_projects') }} p
left join spent s on p.project_id = s.project_id
