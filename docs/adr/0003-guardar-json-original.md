# 3. Guardar el JSON original

Decidido el 24 de diciembre de 2026. Escrito el 31.

## Contexto

La API puede fallar, y las transformaciones pueden tener errores que haya que corregir después.

## Decisión

Guardar la respuesta de la API antes de transformarla (la capa *bronze*), en un fichero por conjunto de datos y mes: `data/raw/precios/2026-12.json`.

## Alternativa

Transformar la respuesta al llegar y guardar solo las tablas. Ocupa menos, pero cualquier corrección obliga a descargar otra vez.

## Consecuencias

- Con `uv run energia --skip-extract` se rehacen las tablas sin llamar a la API.
- Volver a descargar un mes sobrescribe su fichero: no duplica datos, pero tampoco conserva la versión anterior.
- Se guarda el mismo contenido, pero Python vuelve a escribir el JSON: no es una copia byte a byte.
- **En GitHub Actions estos ficheros no se conservan.** Cada ejecución empieza en una máquina nueva y `data/` no se sube al repositorio. Rehacer sin descargar solo sirve donde los ficheros sigan en disco.
