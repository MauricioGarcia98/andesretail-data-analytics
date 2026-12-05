{% macro generate_schema_name(custom_schema_name, node) -%}{{ custom_schema_name or target.schema }}{%- endmacro %}

{# Fuente cruda: Parquet local (DuckDB) o tabla del catálogo raw (Databricks) #}
{% macro raw(name) -%}
  {%- if target.type == 'duckdb' -%} read_parquet('{{ var("data_path") }}/{{ name }}.parquet')
  {%- else -%} {{ target.catalog }}.raw.{{ name }} {%- endif -%}
{%- endmacro %}

{# Serie de fechas portable (DuckDB / Databricks) #}
{% macro date_spine(start, end) -%}
  {%- if target.type == 'duckdb' -%}
    select cast(d as date) as fecha from range(date '{{ start }}', date '{{ end }}' + interval 1 day, interval 1 day) t(d)
  {%- else -%}
    select explode(sequence(date '{{ start }}', date '{{ end }}', interval 1 day)) as fecha
  {%- endif -%}
{%- endmacro %}

{# DuckDB: dow 0=domingo..6=sábado · Spark/Databricks: dayofweek 1=domingo..7=sábado. Error clásico al migrar SQL. #}
{% macro is_weekend(col) -%}
  {%- if target.type == 'duckdb' -%} extract(dow from {{ col }}) in (0, 6)
  {%- else -%} dayofweek({{ col }}) in (1, 7) {%- endif -%}
{%- endmacro %}
