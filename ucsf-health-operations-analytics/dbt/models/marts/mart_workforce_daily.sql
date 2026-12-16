-- Workforce mart: one row per unit per day per role.
select
    s.staff_date as ops_date,
    s.unit_id,
    u.unit_name,
    s.role,
    s.staff_count,
    s.scheduled_hours,
    s.worked_hours,
    s.overtime_hours,
    s.agency_hours,
    round(s.overtime_hours / nullif(s.worked_hours, 0), 4) as overtime_share,
    round(s.agency_hours / nullif(s.worked_hours, 0), 4) as agency_share,
    c.census,
    case when c.census > 0
         then round(s.worked_hours / c.census, 2) else 0 end
        as hours_per_patient_day
from {{ ref('stg_staffing_daily') }} s
left join {{ ref('stg_units') }} u on s.unit_id = u.unit_id
left join {{ ref('stg_census_daily') }} c
    on c.census_date = s.staff_date and c.unit_id = s.unit_id
