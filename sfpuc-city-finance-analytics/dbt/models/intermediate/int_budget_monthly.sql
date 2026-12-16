{{ config(materialized='view', description='Monthly budget vs actual by budget line, with cumulative actuals and variance. Grain: one row per budget line per month.') }}
with monthly as (
    select
        b.budget_line_id,
        b.department_code,
        b.fund_id,
        b.fiscal_year,
        b.adopted_budget_usd,
        b.adjustments_usd,
        b.revised_budget_usd,
        a.actual_month,
        a.actual_amount_usd
    from {{ ref('stg_budgets') }} b
    left join {{ ref('stg_actuals') }} a
        on b.budget_line_id = a.budget_line_id
)
select
    budget_line_id,
    department_code,
    fund_id,
    fiscal_year,
    adopted_budget_usd,
    adjustments_usd,
    revised_budget_usd,
    actual_month,
    actual_amount_usd,
    sum(actual_amount_usd) over (
        partition by budget_line_id order by actual_month
    ) as cumulative_actual_usd,
    actual_amount_usd - revised_budget_usd / 12.0 as monthly_variance_usd
from monthly
