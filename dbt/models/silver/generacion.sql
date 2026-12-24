-- Una fila por tecnología y día. Incluye la fila del total que publica REE, para poder comprobar la suma.
WITH series AS (
    SELECT unnest(included) AS serie
    FROM read_json(
        '{{ var("raw_dir") }}/generacion/*.json',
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
QUALIFY row_number() OVER (PARTITION BY tecnologia_id, fecha ORDER BY generacion_mwh) = 1
