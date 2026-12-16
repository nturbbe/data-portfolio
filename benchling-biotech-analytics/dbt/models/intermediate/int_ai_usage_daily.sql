{{
  config(
    materialized='view',
    description='Daily AI usage per account and agent: runs, tokens, cost, eval pass rate, latency. Grain: one row per account per agent per day.'
  )
}}
select
    run_date,
    account_id,
    agent_name,
    model_name,
    count(*) as run_count,
    sum(total_tokens) as total_tokens,
    sum(cost_usd) as total_cost_usd,
    avg(cost_usd) as avg_cost_per_run_usd,
    sum(eval_pass_int) as eval_passes,
    cast(sum(eval_pass_int) as double) / nullif(count(*), 0) as eval_pass_rate,
    avg(latency_ms) as avg_latency_ms,
    max(latency_ms) as max_latency_ms
from {{ ref('stg_ai_agent_runs') }}
group by 1, 2, 3, 4
