{{
  config(
    materialized='table',
    description='AI usage telemetry, one row per day. Runs, tokens, cost, eval pass rate, latency. Feeds the AI telemetry dashboard and the eval-pass-rate / cost-per-run metrics.'
  )
}}
select
    run_date,
    count(*) as run_count,
    sum(total_tokens) as total_tokens,
    sum(cost_usd) as total_cost_usd,
    avg(cost_usd) as avg_cost_per_run_usd,
    sum(eval_pass_int) as eval_passes,
    cast(sum(eval_pass_int) as double) / nullif(count(*), 0) as eval_pass_rate,
    avg(latency_ms) as avg_latency_ms,
    max(latency_ms) as max_latency_ms,
    count(distinct account_id) as active_accounts
from {{ ref('stg_ai_agent_runs') }}
group by 1
