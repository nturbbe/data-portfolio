{% macro cents_to_dollars(column_name) %}
    -- Convert an integer cents column to dollars. Snowflake + DuckDB compatible.
    cast({{ column_name }} as double) / 100.0
{% endmacro %}

{% macro mask_email(column_name) %}
    -- Mask an email for mart exposure: keep the domain, hide the local part.
    -- Snowflake + DuckDB compatible (regexp_replace + split_part differ, so
    -- this uses only position/substr, which both engines support).
    case
        when {{ column_name }} is null then null
        when position('@' in {{ column_name }}) = 0 then '***'
        else '***@' || substr({{ column_name }}, position('@' in {{ column_name }}) + 1)
    end
{% endmacro %}
