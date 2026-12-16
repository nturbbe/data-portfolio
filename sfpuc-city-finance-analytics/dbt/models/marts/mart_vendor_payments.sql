{{ config(materialized='table', description='Vendor payment summary: POs, committed, paid, remaining, overpayment flag. Grain: one row per vendor.') }}
select
    vendor_id,
    vendor_name,
    count(*) as po_count,
    sum(po_amount_usd) as po_total_usd,
    sum(paid_total_usd) as paid_total_usd,
    sum(remaining_usd) as remaining_usd,
    sum(case when is_overpaid then 1 else 0 end) as overpaid_po_count,
    case
        when sum(case when is_overpaid then 1 else 0 end) > 0 then 'OVERPAID'
        when abs(sum(paid_total_usd) - sum(po_amount_usd)) < 0.01 then 'FULLY_PAID'
        else 'PARTIALLY_PAID'
    end as payment_flag
from {{ ref('int_po_payments') }}
group by 1, 2
