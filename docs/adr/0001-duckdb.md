# 1. DuckDB como base de datos

Decidido el 24 de diciembre de 2026. Escrito el 31.

## Contexto

Hay que limpiar y agregar los precios y la generación de Red Eléctrica. Son unas decenas de miles de filas, y todo se ejecuta en un portátil o en una máquina de GitHub Actions.

## Decisión

Usar DuckDB: una base de datos analítica que funciona dentro del propio programa y guarda todo en un fichero (`data/energia.duckdb`). Lee los JSON descargados con SQL.

## Alternativa

Spark, que reparte el trabajo entre varias máquinas. Con este volumen, un clúster solo añade complejidad.

## Consecuencias

- No hay ningún servidor que instalar, mantener ni pagar.
- Sustituir la base entera es sustituir un fichero. Así los datos malos no llegan a la base anterior.
- No está pensado para que varios programas escriban a la vez. Hoy solo escribe uno.
- Si los datos dejaran de caber en una máquina, habría que revisar esta decisión.
