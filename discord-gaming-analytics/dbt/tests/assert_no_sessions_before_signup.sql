-- Custom data-quality test: no session may occur before the user's signup date.
select s.session_id, s.user_id, s.session_date, u.signup_date
from {{ ref('stg_sessions') }} as s
join {{ ref('stg_users') }} as u
    on s.user_id = u.user_id
where s.session_date < u.signup_date
