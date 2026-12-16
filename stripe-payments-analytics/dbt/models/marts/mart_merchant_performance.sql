-- Merchant performance: GTV, authorisation / refund / dispute rates and
-- net revenue per merchant over the full 90-day window.
select
    m.merchant_id,
    m.merchant_name,
    m.category,
    m.country as merchant_country,
    count(*) as n_attempts,
    sum(p.is_approved) as n_approved,
    round(100.0 * sum(p.is_approved) / count(*), 2) as auth_rate_pct,
    sum(p.captured_amount_cents) / 100.0 as captured_dollars,
    sum(p.refunded_amount_cents) / 100.0 as refunded_dollars,
    sum(p.net_revenue_cents) / 100.0 as net_revenue_dollars,
    round(avg(case when p.is_approved = 1 then p.amount_cents end) / 100.0, 2)
        as avg_approved_ticket_dollars,
    round(100.0 * sum(p.is_refunded) / nullif(sum(p.is_captured), 0), 2) as refund_rate_pct,
    round(100.0 * sum(p.is_disputed) / nullif(sum(p.is_captured), 0), 2) as dispute_rate_pct,
    sum(p.n_disputes) as n_disputes,
    sum(p.n_disputes_lost) as n_disputes_lost,
    count(distinct p.customer_id) as distinct_customers
from {{ ref('int_payment_outcomes') }} p
join {{ ref('stg_merchants') }} m on p.merchant_id = m.merchant_id
group by 1, 2, 3, 4
order by net_revenue_dollars desc
