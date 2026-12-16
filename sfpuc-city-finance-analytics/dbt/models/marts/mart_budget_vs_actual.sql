{{ config(materialized='table', description='Budget vs actual by department x fund for FY2026, with variance flags. Grain: one row per budget line. Feeds the Finance dashboard budget panel.') }}
select
    budget_line_id,
    department_code,
    fund_id,
    fiscal_year,
    adopted_budget_usd,
    adjustments_usd,
    revised_budget_usd,
    sum(actual_amount_usd) as actual_ytd_usd,
    sum(actual_amount_usd) - max(revised_budget_usd) as variance_usd,
    case
        when max(revised_budget_usd) > 0
        then (sum(actual_amount_usd) - max(revised_budget_usd)) / max(revised_budget_usd)
        else null
    end as variance_pct,
    case
        when sum(actual_amount_usd) > max(revised_budget_usd) then 'OVER_BUDGET'
        when sum(actual_amount_usd) < 0.85 * max(revised_budget_usd) then 'UNDERSPEND'
        else 'ON_TRACK'
    end as variance_flag
from {{ ref('int_budget_monthly') }}
group by 1, 2, 3, 4, 5, 6, 7
