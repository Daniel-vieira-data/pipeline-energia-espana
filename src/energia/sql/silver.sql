-- SILVER: del JSON anidado a tablas planas, con tipos correctos y sin duplicados.
CREATE SCHEMA IF NOT EXISTS silver;

CREATE OR REPLACE TABLE silver.precios AS
WITH series AS (
    SELECT unnest(included) AS serie
    FROM read_json(
        getvariable('raw_dir') || '/precios/*.json',
        columns = {included: 'STRUCT(id VARCHAR, "type" VARCHAR, attributes STRUCT("values" STRUCT("value" DOUBLE, "datetime" VARCHAR)[]))[]'}
    )
),
valores AS (
    SELECT serie.id AS indicador_id, unnest(serie.attributes."values") AS v
    FROM series
)
SELECT
    CASE indicador_id WHEN '1001' THEN 'pvpc' WHEN '600' THEN 'spot' END AS mercado,
    CAST(v."datetime" AS TIMESTAMPTZ) AS instante,
    v."value" AS precio_eur_mwh
FROM valores
WHERE indicador_id IN ('1001', '600')
QUALIFY row_number() OVER (PARTITION BY indicador_id, instante ORDER BY precio_eur_mwh) = 1;

CREATE OR REPLACE TABLE silver.generacion AS
WITH series AS (
    SELECT unnest(included) AS serie
    FROM read_json(
        getvariable('raw_dir') || '/generacion/*.json',
        columns = {included: 'STRUCT(id VARCHAR, "type" VARCHAR, attributes STRUCT("type" VARCHAR, "values" STRUCT("value" DOUBLE, "datetime" VARCHAR)[]))[]'}
    )
),
valores AS (
    SELECT
        serie.id AS tecnologia_id,
        serie."type" AS tecnologia,
        serie.attributes."type" AS tipo,
        unnest(serie.attributes."values") AS v
    FROM series
)
SELECT
    CAST(tecnologia_id AS INTEGER) AS tecnologia_id,
    tecnologia,
    tipo,
    CAST(CAST(v."datetime" AS TIMESTAMPTZ) AS DATE) AS fecha,
    v."value" AS generacion_mwh
FROM valores
QUALIFY row_number() OVER (PARTITION BY tecnologia_id, fecha ORDER BY generacion_mwh) = 1;
