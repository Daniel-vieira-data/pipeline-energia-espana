-- La suma de tecnologías debe cuadrar con el total que publica REE (margen del 1 %).
WITH dias AS (
    SELECT
        fecha,
        sum(generacion_mwh) FILTER (WHERE tecnologia <> 'Generación total') AS suma,
        sum(generacion_mwh) FILTER (WHERE tecnologia = 'Generación total') AS total
    FROM {{ ref('generacion') }}
    GROUP BY fecha
)
SELECT *
FROM dias
WHERE coalesce(abs(suma - total) > 0.01 * total, true)
