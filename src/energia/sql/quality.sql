-- Cada SELECT devuelve (nombre del control, número de filas malas). Lo correcto es siempre 0.
SELECT 'precios_nulos' AS control, count(*) AS filas_malas
FROM gold.fact_precio_horario WHERE precio_eur_mwh IS NULL
UNION ALL
SELECT 'generacion_nula', count(*)
FROM gold.fact_generacion_diaria WHERE generacion_mwh IS NULL
UNION ALL
-- Horas reales de cada día: 24, salvo los cambios de hora (23 en marzo y 25 en octubre).
SELECT 'dias_con_horas_incompletas', count(*)
FROM (
    SELECT mercado, fecha FROM gold.fact_precio_horario
    GROUP BY mercado, fecha
    HAVING count(*) <> (
        epoch(CAST(fecha + 1 AS TIMESTAMPTZ)) - epoch(CAST(fecha AS TIMESTAMPTZ))
    ) / 3600
)
UNION ALL
SELECT 'generacion_sin_tecnologia', count(*)
FROM gold.fact_generacion_diaria f
LEFT JOIN gold.dim_tecnologia d USING (tecnologia_id)
WHERE d.tecnologia_id IS NULL
UNION ALL
SELECT 'tecnologia_repetida', count(*)
FROM (SELECT tecnologia_id FROM gold.dim_tecnologia GROUP BY tecnologia_id HAVING count(*) > 1)
UNION ALL
-- La suma de tecnologías debe cuadrar con el total que publica REE (margen del 1 %).
SELECT 'total_no_cuadra', count(*)
FROM (
    SELECT fecha
    FROM silver.generacion
    GROUP BY fecha
    HAVING coalesce(
        abs(
            sum(generacion_mwh) FILTER (WHERE tecnologia <> 'Generación total')
            - sum(generacion_mwh) FILTER (WHERE tecnologia = 'Generación total')
        ) > 0.01 * sum(generacion_mwh) FILTER (WHERE tecnologia = 'Generación total'),
        true
    )
);
