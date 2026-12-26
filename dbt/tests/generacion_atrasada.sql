{{ config(enabled=var('hoy', none) is not none) }}
-- El último día de generación no puede tener más de 3 días. Si no hay ningún día, también falla.
-- Solo se activa cuando se pasa la fecha de hoy (la ejecución diaria): un histórico siempre es antiguo.
SELECT max(fecha) AS ultimo_dia
FROM {{ ref('fact_generacion_diaria') }}
HAVING coalesce(date_diff('day', max(fecha), DATE '{{ var("hoy", "") }}') > 3, true)
