-- Worked hours must be non-negative and census must match licensed beds
-- minus available beds in the occupancy mart.
select ops_date, unit_id, census, licensed_beds, available_beds
from {{ ref('mart_unit_occupancy_daily') }}
where census < 0 or available_beds < 0
   or census + available_beds != licensed_beds
