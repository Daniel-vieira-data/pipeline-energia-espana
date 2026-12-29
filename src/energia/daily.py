"""Ejecución diaria: descarga lo reciente, crea las tablas con dbt y actualiza resumen/diario.csv."""

import argparse
import csv
import logging
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import duckdb
import requests

from energia.extract import DATASETS, extract_month, months_between
from energia.pipeline import build_tables

SQL_DIR = Path(__file__).parent / "sql"
STEPS = ("descargar", "tablas", "resumen")
log = logging.getLogger("energia")


def recent_months(today: date) -> list[str]:
    """Del mes anterior (REE corrige datos) al mes de mañana (los precios salen la víspera)."""
    previous = today.replace(day=1) - timedelta(days=1)
    tomorrow = today + timedelta(days=1)
    return months_between(f"{previous:%Y-%m}", f"{tomorrow:%Y-%m}")


def may_be_empty(month: str, today: date) -> bool:
    """Un mes que empieza mañana, o que acaba de empezar, puede no tener datos todavía."""
    return month > f"{today:%Y-%m}" or (month == f"{today:%Y-%m}" and today.day <= 2)


def extract_recent(today: date, raw_dir: Path) -> None:
    """Un fallo solo se tolera en un mes recién empezado. En los demás, el pipeline se para."""
    for dataset in DATASETS:
        for month in recent_months(today):
            try:
                extract_month(dataset, month, raw_dir)
            except (requests.RequestException, ValueError) as error:
                if not may_be_empty(month, today):
                    raise
                log.warning("Sin datos todavía de %s en %s: %s", dataset, month, error)


def update_summary(con: duckdb.DuckDBPyConnection, target: Path) -> int:
    """Añade o corrige días sin borrar el histórico. Devuelve cuántos días han cambiado."""
    result = con.execute((SQL_DIR / "daily_summary.sql").read_text(encoding="utf-8"))
    columns = [column[0] for column in result.description]
    days = {}
    if target.exists():
        with target.open(encoding="utf-8", newline="") as file:
            days = {row["fecha"]: row for row in csv.DictReader(file)}

    changed = 0
    for values in result.fetchall():
        new = {c: "" if v is None else str(v) for c, v in zip(columns, values, strict=True)}
        old = days.get(new["fecha"], {})
        # Un dato que hoy no llega no borra el que ya teníamos.
        merged = {c: new[c] or old.get(c, "") for c in columns}
        if merged != old:
            days[new["fecha"]] = merged
            changed += 1

    if changed:
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(days[day] for day in sorted(days))
    return changed


def main() -> None:
    parser = argparse.ArgumentParser(description="Actualización diaria del resumen")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("resumen/diario.csv"))
    parser.add_argument("--step", choices=STEPS, help="Hace solo un paso; sin esto, los tres")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

    today = datetime.now(ZoneInfo("Europe/Madrid")).date()
    steps = [args.step] if args.step else STEPS
    if "descargar" in steps:
        extract_recent(today, args.data_dir / "raw")
    if "tablas" in steps:
        build_tables(args.data_dir, today)
    if "resumen" in steps:
        with duckdb.connect(str(args.data_dir / "energia.duckdb"), read_only=True) as con:
            log.info("Resumen: %d días nuevos o corregidos", update_summary(con, args.output))


if __name__ == "__main__":
    main()
