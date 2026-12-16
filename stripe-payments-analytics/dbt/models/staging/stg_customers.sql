select
    customer_id,
    country,
    card_brand,
    card_token, -- fake token only, never a real PAN
    card_last4, -- Stripe test-card last-4 only
    cast(created_date as date) as created_date,
    cast(is_new_customer as boolean) as is_new_customer
from read_csv('{{ var("raw_data_path") }}/customers.csv', header = true, all_varchar = true)
