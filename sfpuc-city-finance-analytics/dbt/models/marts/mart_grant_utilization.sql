{{ config(materialized='table', description='Grant utilization: award, drawn, remaining, utilization rate, flag. Grain: one row per grant.') }}
select
    grant_id,
    grant_name,
    grantor,
    fund_id,
    award_amount_usd,
    drawn_total_usd,
    remaining_usd,
    utilization_rate,
    draw_count,
    case
        when is_overdrawn then 'OVER_DRAWN'
        when utilization_rate > 0.90 then 'HIGH_UTILIZATION'
        when utilization_rate < 0.60 then 'UNDERUTILIZED'
        else 'ON_TRACK'
    end as utilization_flag
from {{ ref('int_grant_utilization') }}
