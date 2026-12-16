-- Custom data-quality test: every session must have a positive duration.
-- Returns rows that violate the rule; the test passes when it returns 0 rows.
select session_id, duration_minutes
from {{ ref('stg_sessions') }}
where duration_minutes <= 0
