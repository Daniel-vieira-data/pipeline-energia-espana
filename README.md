# Pipeline de energía de España

[![CI](https://github.com/Daniel-vieira-data/pipeline-energia-espana/actions/workflows/ci.yml/badge.svg)](https://github.com/Daniel-vieira-data/pipeline-energia-espana/actions/workflows/ci.yml)
[![Daily update](https://github.com/Daniel-vieira-data/pipeline-energia-espana/actions/workflows/daily.yml/badge.svg)](https://github.com/Daniel-vieira-data/pipeline-energia-espana/actions/workflows/daily.yml)

Pipeline que descarga los precios de la electricidad y la generación por tecnología desde la [API pública de Red Eléctrica](https://www.ree.es/es/datos/apidatos), los limpia, comprueba su calidad y los deja en un modelo en estrella listo para analizar.

**[Ver la página: ¿a qué hora es más barata la luz?](https://daniel-vieira-data.github.io/pipeline-energia-espana/)**

![Página con el precio de la luz por horas](docs/img/site_top.png)

**Tecnologías:** Python, SQL, dbt, DuckDB, pytest, GitHub Actions, Apache Airflow, uv

```mermaid
flowchart LR
    API[API de REE] -->|Python| B[Bronze<br/>JSON original]
    subgraph dbt[dbt build, en una base nueva]
        S[Silver<br/>tablas limpias] --> G[Gold<br/>modelo en estrella]
        G --> Q{Pruebas<br/>de datos}
    end
    B --> S
    Q -->|pasan| C[Sustituye a la base anterior]
    Q -->|falla alguna| R[Se conserva la anterior]
    C --> W[CSV diario y página web]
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

`uv run energia` descarga esos meses, y dbt crea y prueba las tablas en `data/energia.duckdb`. Con `--skip-extract` se reutiliza lo ya descargado.

## Actualización automática

GitHub Actions ejecuta el pipeline dos veces al día y actualiza [resumen/diario.csv](resumen/diario.csv), con una fila por día.

| Hora en España (invierno) | Qué dato nuevo busca |
|---|---|
| 09:17 | Generación del día anterior |
| 21:17 | Precios del día siguiente |

El commit lo firma `github-actions[bot]` y solo se hace si hay datos nuevos o corregidos y todos los controles pasan. Una celda vacía significa que el dato aún no se ha publicado, no que valga cero.

Si el último día de generación tiene más de 3 días, la ejecución diaria falla y GitHub la marca en rojo. Se conservan el CSV y la página anteriores: tampoco se publican los precios nuevos hasta que vuelva a haber generación reciente.

Después se publica la página con esos datos. Una hora es barata o cara si se aparta más de un 20 % de la media de ese día; es una regla propia, no oficial.

Para lanzarlo a mano: `uv run python -m energia.daily` y `uv run python -m energia.site`.

## Airflow

[Apache Airflow](https://airflow.apache.org/) es un orquestador: un programa que ejecuta tareas en orden y guarda cómo acabó cada una. [airflow/dags/energia_diaria.py](airflow/dags/energia_diaria.py) define la actualización como un DAG (la lista de tareas y su orden): descargar → crear las tablas → actualizar el resumen → crear la página.

**La actualización diaria la sigue ejecutando GitHub Actions.** El DAG no está desplegado en ningún servidor, y no hace commit del CSV ni publica la página. Frente a la ejecución de GitHub Actions, añade:

| | GitHub Actions | DAG de Airflow |
|---|---|---|
| Estado y registro | Descargar, crear las tablas y resumir van juntos en un paso; la página, en otro | Cada trabajo es una tarea, con su estado y su registro |
| Si falla la API | `requests` repite la petición unos segundos; después, la ejecución falla | Además, la tarea de descarga se reintenta hasta 3 veces, con 10 minutos de espera |
| Horario | En UTC: en verano empieza una hora más tarde | En hora de España todo el año |

El precio es tener una máquina siempre encendida con Airflow. Para una ejecución de este tamaño, GitHub Actions es suficiente.

### Probar el DAG en local

Necesitas Linux (en Windows, [WSL](https://learn.microsoft.com/es-es/windows/wsl/install)). Airflow va en un entorno aparte, fuera del repositorio. Desde la raíz del proyecto:

```bash
export AIRFLOW_HOME="$HOME/airflow-energia"
uv venv --python 3.13 "$AIRFLOW_HOME/venv"
uv pip install --python "$AIRFLOW_HOME/venv" -r airflow/requirements.txt
"$AIRFLOW_HOME/venv/bin/python" -m pytest airflow/tests
```

Las pruebas no descargan datos. Para ejecutar el DAG entero, en la misma terminal:

```bash
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/airflow/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
"$AIRFLOW_HOME/venv/bin/airflow" db migrate
"$AIRFLOW_HOME/venv/bin/airflow" dags test energia_diaria
```

Esta última orden descarga datos reales y puede cambiar `resumen/diario.csv`. Para descartar ese cambio: `git restore resumen/diario.csv`.

## Modelo de datos

| Tabla | Una fila por |
|---|---|
| `gold.fact_precio_horario` | mercado y hora |
| `gold.fact_generacion_diaria` | tecnología y día |
| `gold.dim_tecnologia` | tecnología, con indicador de renovable |
| `gold.dim_fecha` | día, con año, mes y fin de semana |

## Decisiones técnicas

- **Se guarda el JSON original.** Permite rehacer las transformaciones sin volver a llamar a la API, mientras los ficheros sigan en disco. En GitHub Actions no se conservan entre ejecuciones.
- **Se puede ejecutar varias veces sin duplicar datos.** Cada mes sobrescribe su propio fichero y las tablas se reconstruyen.
- **dbt para las transformaciones.** Antes, Python ejecutaba varios archivos SQL en un orden escrito a mano. dbt deduce el orden a partir de las referencias entre tablas y guarda las pruebas junto a cada una. El cambio se hizo en paralelo: el SQL anterior se retiró después de comprobar, con 13 meses de datos, que las cuatro tablas gold eran iguales (precios comparados con 6 decimales).
- **Los datos malos no llegan a gold.** Las tablas se crean en una base nueva, que solo sustituye a la anterior si pasan todas las pruebas de dbt.
- **Cambio de hora.** En octubre las 02:00 ocurren dos veces y `date_trunc` las unía en una sola hora. Se agrupa por tiempo absoluto, y un control compara las horas de cada día con las que debería tener (23, 24 o 25). Una prueba unitaria de dbt, con filas inventadas, comprueba que las dos 02:00 siguen separadas.
- **DuckDB en lugar de Spark.** Son unas decenas de miles de filas: caben en un portátil y un clúster solo añadiría complejidad.

Cuatro de estas decisiones, con su alternativa y sus consecuencias: [docs/adr/](docs/adr/).

Los fallos reales, con su causa y su arreglo: [docs/incidentes.md](docs/incidentes.md).

## Limitaciones

La ejecución diaria descarga el mes anterior y el actual, y reconstruye las tablas con ellos. El histórico largo solo se conserva resumido por día. GitHub Actions puede empezar con retraso; el DAG de Airflow está probado, pero no hay un servidor que lo ejecute.
