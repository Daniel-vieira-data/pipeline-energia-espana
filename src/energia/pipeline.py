"""Punto de entrada: descarga los datos y crea las tablas con dbt."""

import argparse
import json
import logging
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

import duckdb

from energia.extract import extract

DBT_DIR = Path(__file__).parents[2] / "dbt"
log = logging.getLogger("energia")


def build_tables(data_dir: Path, today: date | None = None) -> None:
    """Crea las tablas con dbt en una base nueva, que solo sustituye a la anterior si todo pasa."""
    database = data_dir.resolve() / "energia.duckdb"
    new = database.with_name("energia_nueva.duckdb")
    new.unlink(missing_ok=True)
    env = os.environ | {
        "ENERGIA_RAW_DIR": (data_dir.resolve() / "raw").as_posix(),
        "ENERGIA_DBT_DB": new.as_posix(),
        "DBT_SEND_ANONYMOUS_USAGE_STATS": "false",
        "PYTHONUTF8": "1",
    }
    command = [sys.executable, "-c", "from dbt.cli.main import cli; cli()", "build"]
    command += ["--project-dir", str(DBT_DIR), "--profiles-dir", str(DBT_DIR)]
    if today:  # activa la prueba de datos viejos
        command += ["--vars", json.dumps({"hoy": today.isoformat()})]
    subprocess.run(command, check=True, env=env)  # si dbt falla, lanza un error y para aquí
    new.replace(database)


def run(start: str, end: str, data_dir: Path, skip_extract: bool = False) -> None:
    if not skip_extract:
        files = extract(start, end, data_dir / "raw")
        log.info("Extract: %d ficheros descargados", len(files))
    build_tables(data_dir)
    with duckdb.connect(str(data_dir / "energia.duckdb"), read_only=True) as con:
        for table in ("fact_precio_horario", "fact_generacion_diaria"):
            count = con.execute(f"SELECT count(*) FROM gold.{table}").fetchone()[0]
            log.info("Gold: %s tiene %d filas", table, count)


def main() -> None:
    parser = argparse.ArgumentParser(description="Pipeline del sistema eléctrico español")
    parser.add_argument("--start", required=True, help="Primer mes, YYYY-MM")
    parser.add_argument("--end", required=True, help="Último mes, YYYY-MM")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--skip-extract", action="store_true", help="Reutiliza lo descargado")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run(args.start, args.end, args.data_dir, args.skip_extract)


if __name__ == "__main__":
    main()
