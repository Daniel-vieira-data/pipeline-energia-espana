"""Construye la página web (site/index.html) con los datos ya comprobados."""

import argparse
import csv
import json
from pathlib import Path

import duckdb

HERE = Path(__file__).parent


def read_hours(database: Path) -> list[dict]:
    """Horas del último día publicado, en hora española."""
    with duckdb.connect(str(database), read_only=True) as con:
        con.execute("SET TimeZone = 'Europe/Madrid'")
        result = con.execute((HERE / "sql" / "page_hours.sql").read_text(encoding="utf-8"))
        columns = [column[0] for column in result.description]
        rows = [dict(zip(columns, row, strict=True)) for row in result.fetchall()]
    if not rows:
        raise ValueError("No hay precios PVPC para construir la página")
    return rows


def read_days(summary: Path) -> list[dict]:
    """Histórico diario. Una celda vacía pasa a null: no publicado, no cero."""

    def number(text: str) -> float | None:
        return float(text) if text else None

    with summary.open(encoding="utf-8", newline="") as file:
        return [
            {
                "fecha": row["fecha"],
                "pvpc": number(row["pvpc_medio_eur_mwh"]),
                "renovable": number(row["renovable_pct"]),
            }
            for row in csv.DictReader(file)
        ]


def build_site(database: Path, summary: Path, site_dir: Path) -> Path:
    data = {"hours": read_hours(database), "days": read_days(summary)}
    # Se escapa "<" para que ningún dato pueda cerrar la etiqueta <script>.
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    template = (HERE / "site_template.html").read_text(encoding="utf-8")
    site_dir.mkdir(parents=True, exist_ok=True)
    page = site_dir / "index.html"
    page.write_text(template.replace("/*DATA*/null", payload), encoding="utf-8", newline="\n")
    return page


def main() -> None:
    parser = argparse.ArgumentParser(description="Construye la página web")
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--summary", type=Path, default=Path("resumen/diario.csv"))
    parser.add_argument("--site-dir", type=Path, default=Path("site"))
    args = parser.parse_args()
    print(build_site(args.data_dir / "energia.duckdb", args.summary, args.site_dir))


if __name__ == "__main__":
    main()
