{{ config(materialized='view', description='Vendor payments against purchase orders. One row per payment. Synthetic.') }}
select
    cast(payment_id as varchar) as payment_id,
    cast(po_id as varchar) as po_id,
    cast(vendor_id as varchar) as vendor_id,
    cast(payment_date as date) as payment_date,
    cast(payment_amount_usd as double) as payment_amount_usd,
    cast(payment_method as varchar) as payment_method
from read_csv_auto('{{ var("raw_data_path") }}/vendor_payments.csv', header=true)
