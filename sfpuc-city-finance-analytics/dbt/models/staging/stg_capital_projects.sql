{{ config(materialized='view', description='Capital improvement projects. One row per project. Synthetic.') }}
select
    cast(project_id as varchar) as project_id,
    cast(project_name as varchar) as project_name,
    cast(department_code as varchar) as department_code,
    cast(fund_id as varchar) as fund_id,
    cast(total_budget_usd as double) as total_budget_usd,
    cast(start_month as varchar) as start_month,
    cast(end_month as varchar) as end_month,
    cast(status as varchar) as status
from read_csv_auto('{{ var("raw_data_path") }}/capital_projects.csv', header=true)
