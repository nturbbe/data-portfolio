select
    merchant_id,
    merchant_name,
    category,
    country,
    cast(onboarded_date as date) as onboarded_date,
    cast(base_auth_rate as double) as base_auth_rate
from read_csv('{{ var("raw_data_path") }}/merchants.csv', header = true, all_varchar = true)
