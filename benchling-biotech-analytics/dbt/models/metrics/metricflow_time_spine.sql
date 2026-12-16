{{
  config(
    materialized='table',
    description='MetricFlow time spine: one row per day, 2026-01-01 to 2027-12-31. Required by the dbt Semantic Layer (granularity DAY or smaller). The synthetic data window (2026-09-01 to 2026-11-29) sits inside this range, with headroom on both sides so metrics can be evaluated over full weeks/months.'
  )
}}
{% if target.type == 'snowflake' %}
-- Snowflake: GENERATOR + SEQ4() is the idiomatic way to build a date spine.
select
    dateadd(day, seq4(), date('2026-01-01')) as date_day
from table(generator(rowcount => 731))
{% else %}
-- DuckDB (local dev): RANGE generates the day offsets.
select
    cast(date '2026-01-01' + interval (i) day as date) as date_day
from range(0, 731) as t(i)
{% endif %}
