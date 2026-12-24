{# Usa el nombre del esquema tal cual (gold), sin el prefijo que dbt añade por defecto (main_gold). #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name | trim if custom_schema_name else target.schema }}
{%- endmacro %}
