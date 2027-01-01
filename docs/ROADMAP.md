# Plan del proyecto

Un punto por cambio, de arriba abajo. Un punto está hecho cuando se cumple su criterio y las pruebas pasan.

## Semana 2: pasar a dbt

- [x] **Crear el proyecto dbt** con las tablas silver y gold, en paralelo con el SQL actual.
- [x] **La actualización diaria usa dbt.** `energia.daily` crea las tablas con dbt en `data/energia.duckdb` y se para si falla una prueba. dbt pasa a ser una dependencia normal. Criterio: `resumen/diario.csv` y la página salen igual que antes, y hay una prueba de que con datos malos no se actualiza nada.
- [x] **Retirar el SQL antiguo** de silver, gold y controles, y el código que solo servía para ejecutarlo. Criterio: cada control antiguo tiene su prueba equivalente en dbt, y las pruebas de Python cubren los mismos casos (duplicados, 25 horas en octubre, hora perdida, nulos, total que no cuadra).
- [x] **Cerrar la migración en el README**: diagrama, cómo ejecutarlo y decisión técnica de por qué dbt. Quitar la sección "Migración a dbt (en curso)".

## Semana 3 (28 de diciembre a 1 de enero): fiabilidad y Airflow

Un punto al día, y el viernes queda terminado.

- [x] **Avisar si los datos son viejos.** Prueba de dbt que falla si el último día de generación tiene más de 3 días.
- [x] **Prueba unitaria de dbt** para el día de 25 horas, con filas inventadas.
- [x] **DAG de Airflow** en `airflow/`, con sus propias dependencias fijadas en `airflow/requirements.txt` (incluye pytest) y sus pruebas en `airflow/tests/`, que CI ya ejecuta en un entorno aparte. Tareas: descargar, crear las tablas con dbt, actualizar el resumen y crear la página. Llama al código de `energia` con `uv run`, sin copiarlo. Criterio: una prueba en Linux carga el DAG sin errores y comprueba el orden de las tareas.
- [x] Miércoles 30. **Reintentos en el DAG.** La descarga se reintenta si falla la API; las pruebas de datos no, porque repetirlas da el mismo resultado. Criterio: una prueba comprueba los reintentos de cada tarea.
- [x] Jueves 31. **Decisiones en `docs/adr/`**: una por archivo (DuckDB, dbt, guardar el JSON original, sumar en DECIMAL).
- [ ] Viernes 1. **Explicar Airflow en el README**: qué añade frente a GitHub Actions, que sigue siendo lo que ejecuta la actualización diaria, y cómo probar el DAG en local. Cierre: el README cuenta solo lo que está en `main`, sus órdenes funcionan y sus enlaces abren.
