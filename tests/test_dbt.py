"""El proyecto dbt debe dar las mismas tablas que el SQL actual, y parar con datos malos."""

import os
import subprocess
import sys
from pathlib import Path

import duckdb
import pytest
from test_pipeline import raw_dir  # noqa: F401  (los mismos datos inventados)

from energia.pipeline import transform

DBT_DIR = Path(__file__).parent.parent / "dbt"
# El precio se compara con 6 decimales: el SQL actual suma en DOUBLE y varía en el último.
ROWS = {
    "dim_fecha": "SELECT *",
    "dim_tecnologia": "SELECT *",
    "fact_generacion_diaria": "SELECT *",
    "fact_precio_horario": "SELECT * REPLACE (round(precio_eur_mwh, 6) AS precio_eur_mwh)",
}


def dbt_build(raw: Path, database: Path) -> subprocess.CompletedProcess:
    env = os.environ | {
        "ENERGIA_RAW_DIR": raw.as_posix(),
        "ENERGIA_DBT_DB": database.as_posix(),
        "DBT_SEND_ANONYMOUS_USAGE_STATS": "false",
        "PYTHONUTF8": "1",
    }
    folders = ["--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)]
    folders += ["--target-path", str(database.parent / "target")]
    folders += ["--log-path", str(database.parent / "logs")]
    command = [sys.executable, "-c", "from dbt.cli.main import cli; cli()", "build", *folders]
    return subprocess.run(
        command, check=False, env=env, capture_output=True, text=True, encoding="utf-8"
    )


def test_dbt_da_las_mismas_tablas_que_el_sql_actual(raw_dir, tmp_path):  # noqa: F811
    result = dbt_build(raw_dir, tmp_path / "dbt.duckdb")
    assert result.returncode == 0, result.stdout
    with duckdb.connect(str(tmp_path / "actual.duckdb")) as con:
        transform(con, raw_dir)
        con.execute(f"ATTACH '{(tmp_path / 'dbt.duckdb').as_posix()}' AS dbt (READ_ONLY)")
        for table, rows in ROWS.items():
            assert con.execute(f"SELECT count(*) FROM gold.{table}").fetchone()[0] > 0
            for a, b in (("gold", "dbt.gold"), ("dbt.gold", "gold")):
                extra = con.execute(
                    f"{rows} FROM {a}.{table} EXCEPT ALL {rows} FROM {b}.{table}"
                ).fetchall()
                assert extra == [], f"{table}: filas de {a} que no están en {b}"


@pytest.mark.parametrize(
    ("dataset", "old", "new", "failing_test"),
    [
        ("generacion", '"value": 60', '"value": 999', "total_no_cuadra"),
        ("precios", "T05:00:00", "T04:00:00", "dias_con_horas_incompletas"),
    ],
)
def test_dbt_para_con_datos_malos(raw_dir, tmp_path, dataset, old, new, failing_test):  # noqa: F811
    for file in (raw_dir / dataset).glob("*.json"):
        text = file.read_text(encoding="utf-8")
        assert old in text
        file.write_text(text.replace(old, new), encoding="utf-8")
    result = dbt_build(raw_dir, tmp_path / "dbt.duckdb")
    assert result.returncode != 0
    assert (
        f"FAIL 1 {failing_test}" in result.stdout
        or f"Failure in test {failing_test}" in result.stdout
    )
