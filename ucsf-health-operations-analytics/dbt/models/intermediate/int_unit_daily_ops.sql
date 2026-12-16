-- Daily operations grain: one row per unit per day, census + staffing.
-- Mirrors scripts/spark_pipeline.py build_unit_daily_ops logic.
select
    c.census_date as ops_date,
    c.unit_id,
    u.unit_name,
    u.unit_type,
    c.licensed_beds,
    c.census,
    c.occupancy_rate,
    c.admissions,
    c.discharges,
    c.available_beds,
    coalesce(sum(s.staff_count), 0) as staff_count,
    coalesce(sum(s.scheduled_hours), 0) as scheduled_hours,
    coalesce(sum(s.worked_hours), 0) as worked_hours,
    coalesce(sum(s.overtime_hours), 0) as overtime_hours,
    coalesce(sum(s.agency_hours), 0) as agency_hours,
    case when c.census > 0
         then round(coalesce(sum(s.worked_hours), 0) / c.census, 2)
         else 0 end as hours_per_patient_day,
    case when coalesce(sum(s.worked_hours), 0) > 0
         then round(coalesce(sum(s.overtime_hours), 0)
                    / sum(s.worked_hours), 4)
         else 0 end as overtime_share,
    case when coalesce(sum(s.worked_hours), 0) > 0
         then round(coalesce(sum(s.agency_hours), 0)
                    / sum(s.worked_hours), 4)
         else 0 end as agency_share
from {{ ref('stg_census_daily') }} c
left join {{ ref('stg_units') }} u on c.unit_id = u.unit_id
left join {{ ref('stg_staffing_daily') }} s
    on s.staff_date = c.census_date and s.unit_id = c.unit_id
group by c.census_date, c.unit_id, u.unit_name, u.unit_type,
         c.licensed_beds, c.census, c.occupancy_rate, c.admissions,
         c.discharges, c.available_beds
