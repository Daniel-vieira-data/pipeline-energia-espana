-- Se suma en DECIMAL (exacto): con DOUBLE, el orden de la suma cambia el último decimal, y el redondeo
-- daría valores distintos en cada ejecución aunque los datos fueran los mismos.
-- Una fila por día. Cada tabla se agrupa por día ANTES del join, para que ninguna fila se multiplique.
WITH precios AS (
    SELECT
        fecha,
        round(avg(precio_eur_mwh::DECIMAL(18, 6)) FILTER (WHERE mercado = 'pvpc'), 2) AS pvpc_medio_eur_mwh,
        round(min(precio_eur_mwh) FILTER (WHERE mercado = 'pvpc'), 2) AS pvpc_minimo_eur_mwh,
        round(max(precio_eur_mwh) FILTER (WHERE mercado = 'pvpc'), 2) AS pvpc_maximo_eur_mwh,
        round(avg(precio_eur_mwh::DECIMAL(18, 6)) FILTER (WHERE mercado = 'spot'), 2) AS spot_medio_eur_mwh
    FROM gold.fact_precio_horario
    GROUP BY fecha
),
generacion AS (
    SELECT
        f.fecha,
        round(sum(f.generacion_mwh::DECIMAL(18, 6)), 0)::BIGINT AS generacion_mwh,
        round(
            100 * sum(f.generacion_mwh::DECIMAL(18, 6)) FILTER (WHERE d.es_renovable) / sum(f.generacion_mwh::DECIMAL(18, 6)), 1
        ) AS renovable_pct
    FROM gold.fact_generacion_diaria AS f
    JOIN gold.dim_tecnologia AS d USING (tecnologia_id)
    GROUP BY f.fecha
)
SELECT
    fecha,
    pvpc_medio_eur_mwh,
    pvpc_minimo_eur_mwh,
    pvpc_maximo_eur_mwh,
    spot_medio_eur_mwh,
    generacion_mwh,
    renovable_pct
FROM precios
FULL JOIN generacion USING (fecha)
ORDER BY fecha;
