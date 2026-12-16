select ops_date, unit_id, unit_name, unit_type, licensed_beds, census,
       occupancy_rate, admissions, discharges, available_beds,
       staff_count, scheduled_hours, worked_hours, overtime_hours,
       agency_hours, hours_per_patient_day, overtime_share, agency_share
from {{ ref('int_unit_daily_ops') }}
