"""La actualización diaria como DAG: cuatro tareas en orden. Si una falla, las siguientes no empiezan."""

from datetime import timedelta
from pathlib import Path

import pendulum
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, chain

PROJECT = Path(__file__).resolve().parents[2]
STEPS = {
    "descargar": "energia.daily --step descargar",
    "crear_tablas": "energia.daily --step tablas",
    "actualizar_resumen": "energia.daily --step resumen",
    "crear_pagina": "energia.site",
}
# Solo la descarga depende de algo de fuera (la API), así que solo ella se reintenta.
# Las demás, con los mismos ficheros, fallarían igual: por ejemplo, las pruebas de datos.
RETRIES = {"descargar": 3}

with DAG(
    dag_id="energia_diaria",
    schedule="17 9,21 * * *",
    start_date=pendulum.datetime(2026, 12, 1, tz="Europe/Madrid"),
    catchup=False,  # no ejecuta los días pasados: cada ejecución ya descarga los meses recientes
    max_active_runs=1,  # dos a la vez escribirían en los mismos ficheros
    tags=["energia"],
) as dag:
    # Cada tarea usa el entorno del proyecto (uv run), no el de Airflow.
    chain(
        *[
            BashOperator(
                task_id=name,
                bash_command=f"uv run python -m {step}",
                cwd=str(PROJECT),
                retries=RETRIES.get(name, 0),
                retry_delay=timedelta(minutes=10),
            )
            for name, step in STEPS.items()
        ]
    )
