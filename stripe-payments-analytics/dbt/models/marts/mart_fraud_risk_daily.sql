-- Fraud / risk metrics per day: how many attempts each rule flags,
-- the high-risk share, and the captured dollars sitting in flagged attempts.
select
    p.payment_date,
    count(*) as n_attempts,
    sum(case when f.velocity_flag then 1 else 0 end) as n_velocity_flagged,
    sum(case when f.amount_threshold_flag then 1 else 0 end) as n_amount_flagged,
    sum(case when f.duplicate_flag then 1 else 0 end) as n_duplicate_flagged,
    sum(case when f.risk_score >= 1 then 1 else 0 end) as n_any_flag,
    sum(case when f.risk_tier = 'high' then 1 else 0 end) as n_high_risk,
    round(100.0 * sum(case when f.risk_score >= 1 then 1 else 0 end) / count(*), 2)
        as pct_flagged,
    round(100.0 * sum(case when f.risk_tier = 'high' then 1 else 0 end) / count(*), 2)
        as pct_high_risk,
    sum(case when f.risk_score >= 1 then p.captured_amount_cents else 0 end) / 100.0
        as flagged_captured_dollars,
    sum(case when f.velocity_flag then 1 else 0 end) * 1.0
        / nullif(sum(case when f.risk_score >= 1 then 1 else 0 end), 0) as velocity_share_of_flagged
from {{ ref('int_payment_outcomes') }} p
join {{ ref('int_fraud_flags') }} f on p.payment_id = f.payment_id
group by 1
order by 1
