-- Referential-integrity test: every product event must reference a known
-- account. (Complements the relationships test in _staging.yml; this one
-- surfaces the offending rows for quarantine triage.)
select
    e.event_id,
    e.event_name,
    e.event_ts,
    e.account_id
from {{ ref('stg_product_events') }} e
left join {{ ref('stg_accounts') }} a
    on e.account_id = a.account_id
where a.account_id is null
