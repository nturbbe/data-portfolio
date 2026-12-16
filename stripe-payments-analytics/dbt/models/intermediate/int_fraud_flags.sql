-- Fraud / risk flags per payment attempt, mirroring src/fraud_rules.py:
-- velocity (>5 attempts by the same customer in the trailing 60 minutes),
-- amount threshold (>= $2,500), duplicate (same customer + merchant +
-- amount within the trailing 10 minutes). Computed in SQL so the flags
-- are auditable in the warehouse, not only in Python.
with ordered_payments as (
    select
        payment_id,
        merchant_id,
        customer_id,
        created_at,
        amount_cents,
        -- Attempts by this customer in the trailing 60 minutes, incl. itself.
        count(*) over (
            partition by customer_id
            order by created_at
            range between interval 60 minute preceding and current row
        ) as attempts_last_60min,
        -- Same customer + merchant + amount in the trailing 10 minutes.
        count(*) over (
            partition by customer_id, merchant_id, amount_cents
            order by created_at
            range between interval 10 minute preceding and interval 1 second preceding
        ) as same_key_last_10min
    from {{ ref('stg_payments') }}
)
select
    payment_id,
    merchant_id,
    customer_id,
    created_at,
    amount_cents,
    attempts_last_60min > 5 as velocity_flag,
    amount_cents >= 250000 as amount_threshold_flag,
    same_key_last_10min > 0 as duplicate_flag,
    (case when attempts_last_60min > 5 then 1 else 0 end
        + case when amount_cents >= 250000 then 1 else 0 end
        + case when same_key_last_10min > 0 then 1 else 0 end) as risk_score,
    case
        when (case when attempts_last_60min > 5 then 1 else 0 end
            + case when amount_cents >= 250000 then 1 else 0 end
            + case when same_key_last_10min > 0 then 1 else 0 end) = 0 then 'low'
        when (case when attempts_last_60min > 5 then 1 else 0 end
            + case when amount_cents >= 250000 then 1 else 0 end
            + case when same_key_last_10min > 0 then 1 else 0 end) = 1 then 'medium'
        else 'high'
    end as risk_tier
from ordered_payments
