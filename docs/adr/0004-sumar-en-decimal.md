# 4. Sumar en DECIMAL

Decidido el 24 de diciembre de 2026. Escrito el 31.

## Contexto

`DOUBLE` guarda los números de forma aproximada, así que el resultado de una suma depende del orden. En DuckDB:

| Suma | Con `DOUBLE` | Con `DECIMAL(18, 6)` |
|---|---|---|
| 0.1 + 0.2 + 0.3 | 0.6000000000000001 | 0.600000 |
| 0.3 + 0.2 + 0.1 | 0.6 | 0.600000 |

El resumen diario redondea y compara con lo que ya había. Un último decimal distinto puede cambiar el redondeo y parecer un dato corregido, con su commit, sin que los datos hayan cambiado.

## Decisión

Convertir a `DECIMAL(18, 6)`, que es exacto hasta 6 decimales, antes de sumar o promediar en `dbt/models/gold/fact_precio_horario.sql` y `src/energia/sql/daily_summary.sql`.

## Alternativa

Seguir en `DOUBLE` y redondear al final. No basta: dos valores casi iguales pueden caer a lados distintos del redondeo.

## Consecuencias

- La suma es exacta. La media que devuelve DuckDB vuelve a ser `DOUBLE`, pero parte de esa suma exacta.
- Se descartan los decimales a partir del séptimo.
- La media del día que usa la página (`src/energia/sql/page_hours.sql`) sigue en `DOUBLE`. Solo sirve para marcar horas baratas o caras.

## Qué lo vigila

Nada todavía: si se vuelve a `DOUBLE`, las pruebas actuales siguen pasando, porque sus datos inventados son números enteros.
