-- AI cost sanity test: cost must never be negative and tokens must be > 0.
select
    run_id,
    run_ts,
    total_tokens,
    cost_usd
from {{ ref('stg_ai_agent_runs') }}
where cost_usd < 0
   or total_tokens <= 0
