"""El DAG se carga sin errores y sus tareas van en orden. Necesita el entorno de Airflow (Linux)."""

import runpy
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
