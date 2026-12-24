-- GOLD: modelo en estrella. Los hechos (números) en el centro, las dimensiones (contexto) alrededor.
CREATE SCHEMA IF NOT EXISTS gold;

CREATE OR REPLACE TABLE gold.dim_tecnologia AS
SELECT DISTINCT
    tecnologia_id,
    tecnologia,
    tipo = 'Renovable' AS es_renovable
FROM silver.generacion
WHERE tecnologia <> 'Generación total';

CREATE OR REPLACE TABLE gold.dim_fecha AS
WITH fechas AS (
    SELECT fecha FROM silver.generacion
    UNION
    SELECT CAST(instante AS DATE) FROM silver.precios
)
SELECT
    fecha,
    year(fecha) AS anio,
    month(fecha) AS mes,
    isodow(fecha) AS dia_semana,
    isodow(fecha) >= 6 AS es_fin_de_semana
FROM fechas;

-- Grano: una fila por tecnología y día.
CREATE OR REPLACE TABLE gold.fact_generacion_diaria AS
SELECT fecha, tecnologia_id, generacion_mwh
FROM silver.generacion
WHERE tecnologia <> 'Generación total';

-- Grano: una fila por mercado y hora. El spot puede llegar cada 15 minutos y el PVPC cada hora:
-- la media por hora los deja comparables.
-- No se usa date_trunc: en octubre las 02:00 ocurren dos veces y las juntaría en una sola hora.
CREATE OR REPLACE TABLE gold.fact_precio_horario AS
SELECT
    mercado,
    to_timestamp(floor(epoch(instante) / 3600) * 3600) AS hora_inicio,
    CAST(instante AS DATE) AS fecha,
    avg(precio_eur_mwh) AS precio_eur_mwh
FROM silver.precios
GROUP BY ALL;
