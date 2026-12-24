-- Una fila por día, con sus atributos de calendario.
WITH fechas AS (
    SELECT fecha FROM {{ ref('generacion') }}
    UNION
    SELECT CAST(instante AS DATE) FROM {{ ref('precios') }}
)
SELECT
    fecha,
    year(fecha) AS anio,
    month(fecha) AS mes,
    isodow(fecha) AS dia_semana,
    isodow(fecha) >= 6 AS es_fin_de_semana
FROM fechas
