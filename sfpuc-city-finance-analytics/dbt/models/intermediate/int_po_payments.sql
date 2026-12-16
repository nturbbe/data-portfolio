{{ config(materialized='view', description='Purchase orders with payments rolled up: paid total, remaining balance, overpayment flag. Grain: one row per PO.') }}
with paid as (
    select
        po_id,
        count(*) as payment_count,
        sum(payment_amount_usd) as paid_total_usd
    from {{ ref('stg_vendor_payments') }}
    group by 1
)
select
    po.po_id,
    po.vendor_id,
    po.vendor_name,
    po.department_code,
    po.fund_id,
    po.po_amount_usd,
    po.status as po_status,
    coalesce(p.payment_count, 0) as payment_count,
    coalesce(p.paid_total_usd, 0) as paid_total_usd,
    po.po_amount_usd - coalesce(p.paid_total_usd, 0) as remaining_usd,
    case
        when coalesce(p.paid_total_usd, 0) > po.po_amount_usd + 0.01 then true
        else false
    end as is_overpaid
from {{ ref('stg_purchase_orders') }} po
left join paid p on po.po_id = p.po_id
