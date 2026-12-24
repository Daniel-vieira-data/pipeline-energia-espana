-- Cada día debe tener sus horas reales: 24, salvo los cambios de hora (23 en marzo y 25 en octubre).
SELECT mercado, fecha, count(*) AS horas
FROM {{ ref('fact_precio_horario') }}
GROUP BY mercado, fecha
HAVING count(*) <> (
    epoch(CAST(fecha + 1 AS TIMESTAMPTZ)) - epoch(CAST(fecha AS TIMESTAMPTZ))
) / 3600
