{#
  Date helpers that work on both targets.
  BigQuery and DuckDB spell date arithmetic differently, so models call
  these macros instead of writing target-specific SQL inline.
#}

{% macro days_between(start_col, end_col) %}
  {#- Returns (end_col - start_col) in whole days. -#}
  {% if target.name == 'bigquery' %}
    date_diff({{ end_col }}, {{ start_col }}, day)
  {% else %}
    date_diff('day', {{ start_col }}, {{ end_col }})
  {% endif %}
{% endmacro %}

{% macro add_days(date_col, n) %}
  {% if target.name == 'bigquery' %}
    date_add({{ date_col }}, interval {{ n }} day)
  {% else %}
    {{ date_col }} + interval {{ n }} day
  {% endif %}
{% endmacro %}
