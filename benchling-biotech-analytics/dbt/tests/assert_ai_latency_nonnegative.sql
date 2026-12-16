-- AI telemetry sanity test: latency must never be negative.
-- A negative latency means a broken clock or a bad upstream payload.
select
    run_id,
    run_ts,
    latency_ms
from {{ ref('stg_ai_agent_runs') }}
where latency_ms < 0
