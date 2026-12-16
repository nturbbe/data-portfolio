select
    payment_id,
    merchant_id,
    customer_id,
    cast(created_at as timestamp) as created_at,
    cast(date_trunc('day', cast(created_at as timestamp)) as date) as payment_date,
    cast(amount_cents as bigint) as amount_cents,
    currency,
    card_brand,
    country,
    auth_status,
    nullif(decline_reason, '') as decline_reason,
    cast(captured_amount_cents as bigint) as captured_amount_cents,
    cast(is_fraud_ring_customer as boolean) as is_fraud_ring_customer
from read_csv('{{ var("raw_data_path") }}/payments.csv', header = true, all_varchar = true)
