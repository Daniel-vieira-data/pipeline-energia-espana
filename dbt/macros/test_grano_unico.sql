{# Falla si dos filas comparten la misma combinación de columnas. #}
{% test grano_unico(model, columnas) %}
SELECT {{ columnas | join(', ') }}, count(*) AS copias
FROM {{ model }}
GROUP BY {{ columnas | join(', ') }}
HAVING count(*) > 1
{% endtest %}
