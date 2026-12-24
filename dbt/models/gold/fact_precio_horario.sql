-- Una fila por mercado y hora. El spot puede llegar cada 15 minutos: la media por hora lo hace comparable.
-- No se usa date_trunc: en octubre las 02:00 ocurren dos veces y las juntaría en una sola hora.
-- Se suma en DECIMAL (exacto): con DOUBLE, el último decimal cambia de una ejecución a otra.
SELECT
    mercado,
    to_timestamp(floor(epoch(instante) / 3600) * 3600) AS hora_inicio,
    CAST(instante AS DATE) AS fecha,
    avg(CAST(precio_eur_mwh AS DECIMAL(18, 6))) AS precio_eur_mwh
FROM {{ ref('precios') }}
GROUP BY ALL
