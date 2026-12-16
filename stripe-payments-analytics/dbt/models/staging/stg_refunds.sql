select
    refund_id,
    payment_id,
    merchant_id,
    cast(created_at as timestamp) as created_at,
    cast(refund_amount_cents as bigint) as refund_amount_cents,
    refund_reason
from read_csv('{{ var("raw_data_path") }}/refunds.csv', header = true, all_varchar = true)
