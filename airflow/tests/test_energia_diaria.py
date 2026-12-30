"""El DAG carga, sus tareas van en orden y solo la descarga se reintenta. Necesita Airflow (Linux)."""

import runpy
from datetime import timedelta
from pathlib import Path

DAG_FILE = Path(__file__).parents[1] / "dags" / "energia_diaria.py"


def test_las_tareas_van_en_orden():
    dag = runpy.run_path(str(DAG_FILE))["dag"]
    following = {task.task_id: task.downstream_task_ids for task in dag.tasks}
    assert following == {
        "descargar": {"crear_tablas"},
        "crear_tablas": {"actualizar_resumen"},
        "actualizar_resumen": {"crear_pagina"},
        "crear_pagina": set(),
    }


def test_solo_la_descarga_se_reintenta():
    dag = runpy.run_path(str(DAG_FILE))["dag"]
    assert {task.task_id: task.retries for task in dag.tasks} == {
        "descargar": 3,
        "crear_tablas": 0,
        "actualizar_resumen": 0,
        "crear_pagina": 0,
    }
    assert dag.get_task("descargar").retry_delay == timedelta(minutes=10)
