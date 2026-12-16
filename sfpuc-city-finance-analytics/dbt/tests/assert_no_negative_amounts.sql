-- Control: no negative money amounts anywhere in the marts.
select 'mart_budget_vs_actual' as mart, budget_line_id as grain_id, actual_ytd_usd as amount
from {{ ref('mart_budget_vs_actual') }} where actual_ytd_usd < 0
union all
select 'mart_capital_project_spend', project_id, spent_to_date_usd
from {{ ref('mart_capital_project_spend') }} where spent_to_date_usd < 0
union all
select 'mart_grant_utilization', grant_id, drawn_total_usd
from {{ ref('mart_grant_utilization') }} where drawn_total_usd < 0
union all
select 'mart_vendor_payments', vendor_id, paid_total_usd
from {{ ref('mart_vendor_payments') }} where paid_total_usd < 0
union all
select 'mart_fund_balance', fund_id, ending_balance_usd
from {{ ref('mart_fund_balance') }} where ending_balance_usd < 0
