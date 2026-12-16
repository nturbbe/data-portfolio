{{ config(materialized='table', description='Fund balance roll-forward by fund: beginning + revenue - expenditure = ending, with reconciliation flag. Grain: one row per fund.') }}
select
    fund_id,
    fund_name,
    fund_type,
    beginning_balance_usd,
    total_revenue_usd,
    operating_expenditure_usd,
    capital_expenditure_usd,
    total_expenditure_usd,
    ending_balance_usd,
    ending_balance_usd - beginning_balance_usd as net_change_usd,
    case
        when abs(
            ending_balance_usd
            - (beginning_balance_usd + total_revenue_usd - total_expenditure_usd)
        ) < 0.01 then 'RECONCILED'
        else 'MISMATCH'
    end as reconciliation_flag
from {{ ref('int_fund_balance') }}
