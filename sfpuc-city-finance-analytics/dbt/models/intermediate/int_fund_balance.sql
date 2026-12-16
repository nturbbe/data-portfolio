{{ config(materialized='view', description='Fund balance roll-forward: beginning balance + revenues - expenditures (operating actuals + capital spend) = ending balance. Grain: one row per fund. Reconciliation is asserted by tests/assert_fund_balance_reconciles.sql and the pytest controls.') }}
with revenue as (
    select fund_id, sum(revenue_amount_usd) as total_revenue_usd
    from {{ ref('stg_revenues') }}
    group by 1
),
operating as (
    select fund_id, sum(actual_amount_usd) as operating_expenditure_usd
    from {{ ref('stg_actuals') }}
    group by 1
),
capital as (
    select
        p.fund_id,
        sum(s.spend_amount_usd) as capital_expenditure_usd
    from {{ ref('stg_capital_spend') }} s
    join {{ ref('stg_capital_projects') }} p
        on s.project_id = p.project_id
    group by 1
)
select
    f.fund_id,
    f.fund_name,
    f.fund_type,
    f.beginning_balance_usd,
    coalesce(r.total_revenue_usd, 0) as total_revenue_usd,
    coalesce(o.operating_expenditure_usd, 0) as operating_expenditure_usd,
    coalesce(c.capital_expenditure_usd, 0) as capital_expenditure_usd,
    coalesce(o.operating_expenditure_usd, 0)
        + coalesce(c.capital_expenditure_usd, 0) as total_expenditure_usd,
    f.beginning_balance_usd
        + coalesce(r.total_revenue_usd, 0)
        - coalesce(o.operating_expenditure_usd, 0)
        - coalesce(c.capital_expenditure_usd, 0) as ending_balance_usd
from {{ ref('stg_funds') }} f
left join revenue r on f.fund_id = r.fund_id
left join operating o on f.fund_id = o.fund_id
left join capital c on f.fund_id = c.fund_id
