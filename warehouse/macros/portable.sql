{# Small helpers where DuckDB and BigQuery spell things differently. #}

{% macro month_start(col) -%}{{ return(adapter.dispatch('month_start')(col)) }}{%- endmacro %}
{% macro default__month_start(col) -%}cast(date_trunc('month', {{ col }}) as date){%- endmacro %}
{% macro bigquery__month_start(col) -%}date_trunc({{ col }}, month){%- endmacro %}

{% macro days_between(start_col, end_col) -%}{{ return(adapter.dispatch('days_between')(start_col, end_col)) }}{%- endmacro %}
{% macro default__days_between(start_col, end_col) -%}date_diff('day', {{ start_col }}, {{ end_col }}){%- endmacro %}
{% macro bigquery__days_between(start_col, end_col) -%}date_diff({{ end_col }}, {{ start_col }}, day){%- endmacro %}

{% macro date_lit(value) -%}date '{{ value }}'{%- endmacro %}

{% macro q(name) -%}{{ adapter.quote(name) }}{%- endmacro %}

{% macro float_t() -%}{{ return(adapter.dispatch('float_t')()) }}{%- endmacro %}
{% macro default__float_t() -%}double{%- endmacro %}
{% macro bigquery__float_t() -%}float64{%- endmacro %}

{% macro int_t() -%}{{ return(adapter.dispatch('int_t')()) }}{%- endmacro %}
{% macro default__int_t() -%}bigint{%- endmacro %}
{% macro bigquery__int_t() -%}int64{%- endmacro %}
