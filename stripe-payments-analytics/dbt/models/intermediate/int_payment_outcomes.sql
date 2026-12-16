-- One row per payment attempt, enriched with refund / dispute outcomes.
-- Refunds and disputes are attributed to the payment's date (not the
-- refund/dispute date) so daily revenue reconciles to the payment cohort.
with refunds_agg as (
    select
        payment_id,
        count(*) as n_refunds,
        sum(refund_amount_cents) as refunded_amount_cents
    from {{ ref('stg_refunds') }}
    group by 1
),
disputes_agg as (
    select
        payment_id,
        count(*) as n_disputes,
        sum(dispute_amount_cents) as disputed_amount_cents,
        sum(case when dispute_status = 'lost' then dispute_amount_cents else 0 end)
            as chargeback_lost_cents,
        sum(case when dispute_status = 'won' then 1 else 0 end) as n_disputes_won,
        sum(case when dispute_status = 'lost' then 1 else 0 end) as n_disputes_lost
    from {{ ref('stg_disputes') }}
    group by 1
)
select
    p.payment_id,
    p.merchant_id,
    p.customer_id,
    p.created_at,
    p.payment_date,
    p.amount_cents,
    p.currency,
    p.card_brand,
    p.country,
    p.auth_status,
    p.decline_reason,
    p.captured_amount_cents,
    p.is_fraud_ring_customer,
    coalesce(r.n_refunds, 0) as n_refunds,
    coalesce(r.refunded_amount_cents, 0) as refunded_amount_cents,
    coalesce(d.n_disputes, 0) as n_disputes,
    coalesce(d.disputed_amount_cents, 0) as disputed_amount_cents,
    coalesce(d.chargeback_lost_cents, 0) as chargeback_lost_cents,
    coalesce(d.n_disputes_won, 0) as n_disputes_won,
    coalesce(d.n_disputes_lost, 0) as n_disputes_lost,
    -- Net revenue for this payment: captured minus refunds minus lost chargebacks.
    p.captured_amount_cents
        - coalesce(r.refunded_amount_cents, 0)
        - coalesce(d.chargeback_lost_cents, 0) as net_revenue_cents,
    case when p.auth_status = 'approved' then 1 else 0 end as is_approved,
    case when p.captured_amount_cents > 0 then 1 else 0 end as is_captured,
    case when coalesce(r.refunded_amount_cents, 0) > 0 then 1 else 0 end as is_refunded,
    case when coalesce(d.n_disputes, 0) > 0 then 1 else 0 end as is_disputed
from {{ ref('stg_payments') }} p
left join refunds_agg r on p.payment_id = r.payment_id
left join disputes_agg d on p.payment_id = d.payment_id
