-- Control: ending balance must equal beginning + revenue - expenditure, to the cent.
-- Any row returned is a reconciliation failure.
select
    fund_id,
    beginning_balance_usd,
    total_revenue_usd,
    total_expenditure_usd,
    ending_balance_usd
from {{ ref('mart_fund_balance') }}
where abs(
    ending_balance_usd
    - (beginning_balance_usd + total_revenue_usd - total_expenditure_usd)
) >= 0.01
