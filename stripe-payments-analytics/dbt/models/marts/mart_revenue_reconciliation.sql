-- Revenue reconciliation, daily: authorised vs captured vs refunded vs
-- lost chargebacks vs net. The reconciliation gap (authorised - captured)
-- is the voided / uncaptured authorisation amount; net must equal
-- captured - refunded - chargeback_lost (enforced by a dbt test).
select
    payment_date,
    sum(case when is_approved = 1 then amount_cents else 0 end) / 100.0
        as authorized_dollars,
    sum(captured_amount_cents) / 100.0 as captured_dollars,
    (sum(case when is_approved = 1 then amount_cents else 0 end)
        - sum(captured_amount_cents)) / 100.0 as uncaptured_authorized_dollars,
    sum(refunded_amount_cents) / 100.0 as refunded_dollars,
    sum(chargeback_lost_cents) / 100.0 as chargeback_lost_dollars,
    sum(net_revenue_cents) / 100.0 as net_revenue_dollars,
    round(100.0 * sum(captured_amount_cents)
        / nullif(sum(case when is_approved = 1 then amount_cents else 0 end), 0), 2)
        as capture_rate_pct,
    round(100.0 * sum(net_revenue_cents)
        / nullif(sum(captured_amount_cents), 0), 2) as net_retention_pct
from {{ ref('int_payment_outcomes') }}
group by 1
order by 1
