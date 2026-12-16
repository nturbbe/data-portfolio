-- Daily payments summary: volume, authorisation, capture, refunds,
-- disputes and net revenue per day. One row per day in the window.
select
    payment_date,
    count(*) as n_attempts,
    sum(is_approved) as n_approved,
    sum(is_captured) as n_captured,
    round(100.0 * sum(is_approved) / count(*), 2) as auth_rate_pct,
    round(100.0 * sum(is_captured) / nullif(sum(is_approved), 0), 2) as capture_rate_pct,
    sum(amount_cents) / 100.0 as gross_attempted_dollars,
    sum(case when is_approved = 1 then amount_cents else 0 end) / 100.0
        as authorized_dollars,
    sum(captured_amount_cents) / 100.0 as captured_dollars,
    sum(refunded_amount_cents) / 100.0 as refunded_dollars,
    sum(chargeback_lost_cents) / 100.0 as chargeback_lost_dollars,
    sum(net_revenue_cents) / 100.0 as net_revenue_dollars,
    round(avg(case when is_approved = 1 then amount_cents end) / 100.0, 2)
        as avg_approved_ticket_dollars,
    sum(is_refunded) as n_refunded_payments,
    round(100.0 * sum(is_refunded) / nullif(sum(is_captured), 0), 2) as refund_rate_pct,
    sum(n_disputes) as n_disputes,
    round(100.0 * sum(is_disputed) / nullif(sum(is_captured), 0), 2) as dispute_rate_pct,
    count(distinct customer_id) as distinct_customers,
    count(distinct merchant_id) as distinct_merchants
from {{ ref('int_payment_outcomes') }}
group by 1
order by 1
