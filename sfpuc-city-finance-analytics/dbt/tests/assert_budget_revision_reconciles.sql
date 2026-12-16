-- Control: revised budget must equal adopted budget + adjustments, to the cent.
-- Any row returned is a reconciliation failure.
select
    budget_line_id,
    adopted_budget_usd,
    adjustments_usd,
    revised_budget_usd,
    adopted_budget_usd + adjustments_usd as expected_revised_usd
from {{ ref('stg_budgets') }}
where abs(revised_budget_usd - (adopted_budget_usd + adjustments_usd)) >= 0.01
