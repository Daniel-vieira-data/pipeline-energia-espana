-- Una fila por mercado e instante. Si un dato llega dos veces, se queda una sola fila.
WITH series AS (
    SELECT unnest(included) AS serie
    FROM read_json(
        '{{ var("raw_dir") }}/precios/*.json',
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
QUALIFY row_number() OVER (PARTITION BY indicador_id, instante ORDER BY precio_eur_mwh) = 1
