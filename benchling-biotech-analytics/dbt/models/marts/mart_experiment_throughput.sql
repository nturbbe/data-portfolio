{{
  config(
    materialized='table',
    description='R&D throughput, one row per account per week. Experiments created/completed, notebook entries, registry entries, sequences uploaded, and experiment completion rate. Feeds the Product / R&D throughput view.'
  )
}}
select
    date_trunc('week', event_date) as week_start,
    account_id,
    sum(is_experiment_created) as experiments_created,
    sum(is_experiment_completed) as experiments_completed,
    sum(case when event_name = 'notebook_entry_created' then 1 else 0 end) as notebook_entries,
    sum(case when event_name in ('registry_entry_created', 'registry_entry_updated') then 1 else 0 end) as registry_events,
    sum(case when event_name = 'sequence_uploaded' then 1 else 0 end) as sequences_uploaded,
    count(*) as total_events,
    case
        when sum(is_experiment_created) > 0
        then cast(sum(is_experiment_completed) as double) / sum(is_experiment_created)
        else null
    end as experiment_completion_rate
from {{ ref('stg_product_events') }}
group by 1, 2
