{{ config(materialized='view', description='Purchase orders. One row per PO. Vendors are fictional. Synthetic.') }}
select
    cast(po_id as varchar) as po_id,
    cast(vendor_id as varchar) as vendor_id,
    cast(vendor_name as varchar) as vendor_name,
    cast(department_code as varchar) as department_code,
    cast(fund_id as varchar) as fund_id,
    cast(po_amount_usd as double) as po_amount_usd,
    cast(po_date as date) as po_date,
    cast(status as varchar) as status
from read_csv_auto('{{ var("raw_data_path") }}/purchase_orders.csv', header=true)
