-- Singular test: net revenue must reconcile exactly —
-- net = captured - refunded - lost chargebacks — on every day.
-- Any row returned is a failure.
select
    payment_date,
    captured_dollars,
    refunded_dollars,
    chargeback_lost_dollars,
    net_revenue_dollars
from {{ ref('mart_revenue_reconciliation') }}
where abs(net_revenue_dollars - (captured_dollars - refunded_dollars - chargeback_lost_dollars)) > 0.01
