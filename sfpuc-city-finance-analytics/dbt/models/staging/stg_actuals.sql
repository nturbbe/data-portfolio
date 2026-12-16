{{ config(materialized='view', description='Monthly actual expenditures by budget line. One row per budget line per month. Synthetic.') }}
select
    cast(budget_line_id as varchar) as budget_line_id,
    cast(department_code as varchar) as department_code,
    cast(fund_id as varchar) as fund_id,
    cast(fiscal_year as varchar) as fiscal_year,
    cast(actual_month as varchar) as actual_month,
    cast(actual_amount_usd as double) as actual_amount_usd
from read_csv_auto('{{ var("raw_data_path") }}/actuals.csv', header=true)
