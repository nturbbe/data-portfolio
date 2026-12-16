{{ config(materialized='view', description='Adopted budget lines by department x fund, with adjustments and revised budget. One row per budget line. Synthetic.') }}
select
    cast(budget_line_id as varchar) as budget_line_id,
    cast(department_code as varchar) as department_code,
    cast(fund_id as varchar) as fund_id,
    cast(fiscal_year as varchar) as fiscal_year,
    cast(adopted_budget_usd as double) as adopted_budget_usd,
    cast(adjustments_usd as double) as adjustments_usd,
    cast(revised_budget_usd as double) as revised_budget_usd
from read_csv_auto('{{ var("raw_data_path") }}/budgets.csv', header=true)
