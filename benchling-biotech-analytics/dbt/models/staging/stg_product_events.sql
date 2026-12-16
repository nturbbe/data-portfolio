{{
  config(
    materialized='view',
    description='Cleaned synthetic product events. One row per event. event_name is governed by docs/taxonomy.yml; the singular test assert_events_in_taxonomy fails on any event outside the taxonomy. Flag columns drive the semantic-layer measures (experiment throughput, AI invocations).'
  )
}}
{% if target.type == 'snowflake' %}
select
    event_id,
    cast(event_ts as timestamp) as event_ts,
    cast(event_ts as date) as event_date,
    account_id,
    user_id,
    event_name,
    project_id,
    entity_type,
    entity_id,
    case when event_name = 'experiment_created' then 1 else 0 end as is_experiment_created,
    case when event_name = 'experiment_completed' then 1 else 0 end as is_experiment_completed,
    case when event_name in ('ai_agent_invoked', 'ai_result_accepted', 'ai_result_rejected') then 1 else 0 end as is_ai_event,
    case when event_name = 'ai_result_accepted' then 1 else 0 end as is_ai_accepted,
    case when event_name = 'ai_result_rejected' then 1 else 0 end as is_ai_rejected
from {{ source('raw', 'product_events') }}
{% else %}
select
    cast(event_id as varchar) as event_id,
    cast(event_ts as timestamp) as event_ts,
    cast(event_ts as date) as event_date,
    cast(account_id as varchar) as account_id,
    cast(user_id as varchar) as user_id,
    cast(event_name as varchar) as event_name,
    cast(project_id as varchar) as project_id,
    cast(entity_type as varchar) as entity_type,
    cast(entity_id as varchar) as entity_id,
    case when event_name = 'experiment_created' then 1 else 0 end as is_experiment_created,
    case when event_name = 'experiment_completed' then 1 else 0 end as is_experiment_completed,
    case when event_name in ('ai_agent_invoked', 'ai_result_accepted', 'ai_result_rejected') then 1 else 0 end as is_ai_event,
    case when event_name = 'ai_result_accepted' then 1 else 0 end as is_ai_accepted,
    case when event_name = 'ai_result_rejected' then 1 else 0 end as is_ai_rejected
from read_csv_auto('{{ var("raw_data_path") }}/product_events.csv', header=true)
{% endif %}
