# Pipeline de energía de España

[![CI](https://github.com/Daniel-vieira-data/pipeline-energia-espana/actions/workflows/ci.yml/badge.svg)](https://github.com/Daniel-vieira-data/pipeline-energia-espana/actions/workflows/ci.yml)
[![Daily update](https://github.com/Daniel-vieira-data/pipeline-energia-espana/actions/workflows/daily.yml/badge.svg)](https://github.com/Daniel-vieira-data/pipeline-energia-espana/actions/workflows/daily.yml)

Pipeline que descarga los precios de la electricidad y la generación por tecnología desde la [API pública de Red Eléctrica](https://www.ree.es/es/datos/apidatos), los limpia, comprueba su calidad y los deja en un modelo en estrella listo para analizar.

**[Ver la página: ¿a qué hora es más barata la luz?](https://daniel-vieira-data.github.io/pipeline-energia-espana/)**

![Página con el precio de la luz por horas](docs/img/site_top.png)

**Tecnologías:** Python 3.12, SQL, DuckDB, pytest, GitHub Actions, uv

```mermaid
flowchart LR
    API[API de REE] -->|Python| B[Bronze<br/>JSON original]
    B -->|SQL| S[Silver<br/>tablas limpias]
    S -->|SQL| G[Gold<br/>modelo en estrella]
    G --> Q{Controles<br/>de calidad}
    Q -->|bien| C[Se guardan los cambios]
    Q -->|mal| R[Se deshacen]
```

## Qué dicen los datos (diciembre de 2025 a noviembre de 2026)

- El 55,7 % de la electricidad generada fue renovable.
- La hora más barata de la tarifa regulada (PVPC) fue de media la de las 14:00, a 75 €/MWh. La más cara, la de las 21:00, a 260 €/MWh.
- Los días con más proporción de renovables tuvieron precios de mercado más bajos (correlación de -0,75).

## Cómo ejecutarlo

Necesitas [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run energia --start 2025-12 --end 2026-11
uv run pytest
```

El resultado queda en `data/energia.duckdb`.

## Actualización automática

GitHub Actions ejecuta el pipeline dos veces al día y actualiza [resumen/diario.csv](resumen/diario.csv), con una fila por día.

| Hora en España (invierno) | Qué dato nuevo busca |
|---|---|
| 09:17 | Generación del día anterior |
| 21:17 | Precios del día siguiente |

El commit lo firma `github-actions[bot]` y solo se hace si hay datos nuevos o corregidos y todos los controles pasan. Una celda vacía significa que el dato aún no se ha publicado, no que valga cero.

Después se publica la página con esos datos. Una hora es barata o cara si se aparta más de un 20 % de la media de ese día; es una regla propia, no oficial.

Para lanzarlo a mano: `uv run python -m energia.daily` y `uv run python -m energia.site`.

## Migración a dbt (en curso)

La carpeta [dbt/](dbt) crea las tablas silver y gold con dbt, con 18 pruebas de datos. La actualización diaria ya usa dbt; `uv run energia` todavía usa el SQL de `src/energia/sql`, hasta que se retire. Una prueba en CI exige que las dos versiones den las mismas tablas (precios comparados con 6 decimales).

```bash
uv run dbt build --project-dir dbt --profiles-dir dbt
```

## Modelo de datos

| Tabla | Una fila por |
|---|---|
| `gold.fact_precio_horario` | mercado y hora |
| `gold.fact_generacion_diaria` | tecnología y día |
| `gold.dim_tecnologia` | tecnología, con indicador de renovable |
| `gold.dim_fecha` | día, con año, mes y fin de semana |

## Decisiones técnicas

- **Se guarda el JSON original.** Permite rehacer las transformaciones sin volver a llamar a la API.
- **Se puede ejecutar varias veces sin duplicar datos.** Cada mes sobrescribe su propio fichero y las tablas se reconstruyen.
- **Los datos malos no llegan a gold.** La actualización diaria crea las tablas en una base nueva que solo sustituye a la anterior si pasan todas las pruebas de dbt; `uv run energia` usa una transacción.
- **Cambio de hora.** En octubre las 02:00 ocurren dos veces y `date_trunc` las unía en una sola hora. Se agrupa por tiempo absoluto, y un control compara las horas de cada día con las que debería tener (23, 24 o 25).
- **DuckDB en lugar de Spark.** Son unas decenas de miles de filas: caben en un portátil y un clúster solo añadiría complejidad.

## Limitaciones

La ejecución diaria descarga el mes anterior y el actual, y reconstruye las tablas con ellos. El histórico largo solo se conserva resumido por día. GitHub Actions puede empezar con retraso; con más pasos y dependencias, lo siguiente sería un orquestador como Airflow.
