"""Tests del pipeline completo con dbt: rápidos y sin depender de internet."""

import re
import subprocess

import duckdb
import pytest
from conftest import write_raw

from energia.extract import months_between
from energia.pipeline import run


@pytest.fixture(scope="module")
def con(tmp_path_factory):
    """Tablas creadas una sola vez con datos buenos: si un control fallase, run daría error."""
    data_dir = tmp_path_factory.mktemp("datos")
    write_raw(data_dir / "raw")
    run("2026-01", "2026-01", data_dir, skip_extract=True)
    with duckdb.connect(str(data_dir / "energia.duckdb"), read_only=True) as con:
        yield con


def test_months_between_cruza_el_anio():
    assert months_between("2025-11", "2026-02") == ["2025-11", "2025-12", "2026-01", "2026-02"]


def test_elimina_duplicados_y_promedia_por_hora(con):
    result = con.execute(
        "SELECT mercado, count(*), avg(precio_eur_mwh) FROM gold.fact_precio_horario "
        "WHERE fecha = '2026-01-01' GROUP BY mercado ORDER BY mercado"
    ).fetchall()
    assert result == [("pvpc", 24, 100), ("spot", 24, 20)]


def test_el_total_no_se_cuenta_como_tecnologia(con):
    total = con.execute("SELECT sum(generacion_mwh) FROM gold.fact_generacion_diaria").fetchone()
    assert total == (100,)


def test_el_cambio_de_hora_de_octubre_tiene_25_horas(con):
    count = con.execute("SELECT count(*) FROM gold.fact_precio_horario WHERE fecha = '2026-10-25'")
    assert count.fetchone() == (25,)


@pytest.mark.parametrize(
    ("dataset", "changes", "failing_test"),
    [
        ("generacion", {'"value": 60': '"value": 999'}, "total_no_cuadra"),
        # El total se ajusta a 40 para que cuadre y solo falle el control de nulos.
        (
            "generacion",
            {'"value": 60': '"value": null', '"value": 100': '"value": 40'},
            "not_null_fact_generacion_diaria_generacion_mwh",
        ),
        (
            "precios",
            {'"value": 100': '"value": null'},
            "not_null_fact_precio_horario_precio_eur_mwh",
        ),
        ("precios", {"T05:00:00": "T04:00:00"}, "dias_con_horas_incompletas"),
    ],
)
def test_con_datos_malos_se_conservan_los_anteriores(
    raw_dir, capfd, monkeypatch, dataset, changes, failing_test
):
    monkeypatch.setenv("DBT_USE_COLORS", "false")  # sin códigos de color en el texto
    database = raw_dir.parent / "energia.duckdb"
    database.write_bytes(b"datos buenos de antes")
    for file in (raw_dir / dataset).glob("2026-01*.json"):
        text = file.read_text(encoding="utf-8")
        for old, new in changes.items():
            assert old in text
            text = text.replace(old, new)
        file.write_text(text, encoding="utf-8")
    with pytest.raises(subprocess.CalledProcessError):
        run("2026-01", "2026-01", raw_dir.parent, skip_extract=True)
    assert re.findall(r" of \d+ FAIL \d+ (\w+)", capfd.readouterr().out) == [failing_test]
    assert database.read_bytes() == b"datos buenos de antes"
