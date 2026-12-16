{{
  config(
    materialized='view',
    description='Cleaned synthetic AI agent run telemetry. One row per AI agent invocation. eval_pass_int (1/0) and total_tokens drive the AI telemetry mart and the eval-pass-rate / cost-per-run metrics.'
  )
}}
{% if target.type == 'snowflake' %}
select
    run_id,
    cast(run_ts as timestamp) as run_ts,
    cast(run_ts as date) as run_date,
    account_id,
    user_id,
    agent_name,
    model_name,
    cast(prompt_tokens as number) as prompt_tokens,
    cast(completion_tokens as number) as completion_tokens,
    cast(total_tokens as number) as total_tokens,
    cast(latency_ms as number) as latency_ms,
    cast(eval_pass as boolean) as eval_pass,
    case when cast(eval_pass as boolean) then 1 else 0 end as eval_pass_int,
    cast(cost_usd as float) as cost_usd
from {{ source('raw', 'ai_agent_runs') }}
{% else %}
select
    cast(run_id as varchar) as run_id,
    cast(run_ts as timestamp) as run_ts,
    cast(run_ts as date) as run_date,
    cast(account_id as varchar) as account_id,
    cast(user_id as varchar) as user_id,
    cast(agent_name as varchar) as agent_name,
    cast(model_name as varchar) as model_name,
    cast(prompt_tokens as integer) as prompt_tokens,
    cast(completion_tokens as integer) as completion_tokens,
    cast(total_tokens as integer) as total_tokens,
    cast(latency_ms as integer) as latency_ms,
    cast(eval_pass as boolean) as eval_pass,
    case when cast(eval_pass as boolean) then 1 else 0 end as eval_pass_int,
    cast(cost_usd as double) as cost_usd
from read_csv_auto('{{ var("raw_data_path") }}/ai_agent_runs.csv', header=true)
{% endif %}
