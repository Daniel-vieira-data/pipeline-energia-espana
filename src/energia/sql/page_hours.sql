-- Horas del último día con PVPC publicado, con su nivel de precio.
WITH ultimo_dia AS (
    SELECT max(fecha) AS fecha
    FROM gold.fact_precio_horario
    WHERE mercado = 'pvpc'
),
horas AS (
    SELECT
        p.fecha,
        p.hora_inicio,
        p.precio_eur_mwh,
        avg(p.precio_eur_mwh) OVER () AS media_dia
    FROM gold.fact_precio_horario AS p
    JOIN ultimo_dia AS u ON p.fecha = u.fecha
    WHERE p.mercado = 'pvpc'
)
SELECT
    strftime(fecha, '%Y-%m-%d') AS fecha,
    strftime(hora_inicio, '%H:%M') AS hora,
    round(precio_eur_mwh / 1000, 4) AS eur_kwh,
    -- Regla propia: barata o cara es apartarse más de un 20 % de la media de ese día.
    CASE
        WHEN precio_eur_mwh < media_dia * 0.8 THEN 'cheap'
        WHEN precio_eur_mwh > media_dia * 1.2 THEN 'expensive'
        ELSE 'normal'
    END AS nivel
FROM horas
ORDER BY hora_inicio;
