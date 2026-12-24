"""Punto de entrada: ejecuta extract -> transform -> controles de calidad."""

import argparse
import logging
from pathlib import Path

import duckdb

from energia.extract import extract

SQL_DIR = Path(__file__).parent / "sql"
log = logging.getLogger("energia")


def transform(con: duckdb.DuckDBPyConnection, raw_dir: Path) -> None:
    """Ejecuta los .sql en orden: silver (limpio) y después gold (modelo en estrella)."""
    con.execute("SET TimeZone = 'Europe/Madrid'")
    con.execute(f"SET VARIABLE raw_dir = '{raw_dir.as_posix()}'")
    for name in ("silver.sql", "gold.sql"):
        con.execute((SQL_DIR / name).read_text(encoding="utf-8"))


def check_quality(con: duckdb.DuckDBPyConnection) -> None:
    """Cada control es una consulta que cuenta filas malas. Si hay alguna, el pipeline falla."""
    rows = con.execute((SQL_DIR / "quality.sql").read_text(encoding="utf-8")).fetchall()
    failures = [f"{name}: {bad} filas" for name, bad in rows if bad > 0]
    if failures:
        raise ValueError("Controles de calidad fallidos -> " + "; ".join(failures))
    log.info("Calidad: %d controles superados", len(rows))


def run(start: str, end: str, data_dir: Path, skip_extract: bool = False) -> None:
    raw_dir = data_dir / "raw"
    if not skip_extract:
        files = extract(start, end, raw_dir)
        log.info("Extract: %d ficheros descargados", len(files))
    with duckdb.connect(str(data_dir / "energia.duckdb")) as con:
        # Transacción: si falla un control, se deshace todo y quedan los datos buenos de antes.
        con.begin()
        try:
            transform(con, raw_dir)
            check_quality(con)
            con.commit()
        except Exception:
            con.rollback()
            raise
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
