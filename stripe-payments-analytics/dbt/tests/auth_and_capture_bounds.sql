-- Singular test: captured dollars can never exceed authorised dollars
-- on any day, and the auth rate must stay within 0-100%.
select payment_date, auth_rate_pct, authorized_dollars, captured_dollars
from {{ ref('mart_daily_payments_summary') }}
where auth_rate_pct < 0 or auth_rate_pct > 100
   or captured_dollars > authorized_dollars + 0.01
