-- Occupancy must stay within [0, 1]. Any row outside is a failure.
select ops_date, unit_id, occupancy_rate
from {{ ref('mart_unit_occupancy_daily') }}
where occupancy_rate < 0 or occupancy_rate > 1
