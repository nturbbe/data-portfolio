-- Event-taxonomy governance test.
-- Fails (returns rows) if any product event has an event_name that is NOT
-- in the approved taxonomy (dbt seed taxonomy_events, mirroring
-- docs/taxonomy.yml). Out-of-taxonomy events must be quarantined, not
-- silently dropped — see docs/event_taxonomy.md.
select
    event_id,
    event_name,
    event_ts,
    account_id
from {{ ref('stg_product_events') }}
where event_name not in (select event_name from {{ ref('taxonomy_events') }})
