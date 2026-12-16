select
    dispute_id,
    payment_id,
    merchant_id,
    cast(created_at as timestamp) as created_at,
    cast(dispute_amount_cents as bigint) as dispute_amount_cents,
    dispute_reason,
    dispute_status
from read_csv('{{ var("raw_data_path") }}/disputes.csv', header = true, all_varchar = true)
