{{ config(materialized='view', description='Grants with draws rolled up: drawn total, remaining balance, utilization, over-draw flag. Grain: one row per grant.') }}
with drawn as (
    select
        grant_id,
        count(*) as draw_count,
        sum(draw_amount_usd) as drawn_total_usd
    from {{ ref('stg_grant_draws') }}
    group by 1
)
select
    g.grant_id,
    g.grant_name,
    g.grantor,
    g.fund_id,
    g.award_amount_usd,
    g.status as grant_status,
    coalesce(d.draw_count, 0) as draw_count,
    coalesce(d.drawn_total_usd, 0) as drawn_total_usd,
    g.award_amount_usd - coalesce(d.drawn_total_usd, 0) as remaining_usd,
    case
        when g.award_amount_usd > 0
        then coalesce(d.drawn_total_usd, 0) / g.award_amount_usd
        else null
    end as utilization_rate,
    case
        when coalesce(d.drawn_total_usd, 0) > g.award_amount_usd + 0.01 then true
        else false
    end as is_overdrawn
from {{ ref('stg_grants') }} g
left join drawn d on g.grant_id = d.grant_id
