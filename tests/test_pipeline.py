"""Tests con datos inventados y pequeños: rápidos y sin depender de internet."""

import json
from datetime import UTC, datetime, timedelta

import duckdb
import pytest

from energia.extract import months_between
from energia.pipeline import check_quality, run, transform


def serie(id_, type_, values, tipo=None):
    return {"id": id_, "type": type_, "attributes": {"type": tipo, "values": values}}


@pytest.fixture
def raw_dir(tmp_path):
    hours = [f"2026-01-01T{h:02d}:00:00.000+01:00" for h in range(24)]
    quarters = [f"2026-01-01T{h:02d}:{m}:00.000+01:00" for h in range(24) for m in ("00", "30")]
    day = "2026-01-01T00:00:00.000+01:00"
    payloads = {
        "precios": [
            serie("1001", "PVPC", [{"value": 100, "datetime": t} for t in hours]),
            serie(
                "600",
                "Spot",
                [{"value": 10 if ":00:00." in t else 30, "datetime": t} for t in quarters],
            ),
        ],
        "generacion": [
            serie("1", "Eólica", [{"value": 60, "datetime": day}], "Renovable"),
            serie("2", "Nuclear", [{"value": 40, "datetime": day}], "No-Renovable"),
            serie("3", "Generación total", [{"value": 100, "datetime": day}], "total"),
        ],
    }
    raw = tmp_path / "raw"
    for name, included in payloads.items():
        (raw / name).mkdir(parents=True)
        text = json.dumps({"included": included})
        # El mismo contenido en dos ficheros: simula una descarga duplicada.
        for month in ("2026-01", "2026-01-copia"):
            (raw / name / f"{month}.json").write_text(text, encoding="utf-8")
    return raw


@pytest.fixture
def con(raw_dir):
    con = duckdb.connect()
    transform(con, raw_dir)
    yield con
    con.close()


def test_months_between_cruza_el_anio():
    assert months_between("2025-11", "2026-02") == ["2025-11", "2025-12", "2026-01", "2026-02"]


def test_elimina_duplicados_y_promedia_por_hora(con):
    result = con.execute(
        "SELECT mercado, count(*), avg(precio_eur_mwh) FROM gold.fact_precio_horario "
        "GROUP BY mercado ORDER BY mercado"
    ).fetchall()
    assert result == [("pvpc", 24, 100), ("spot", 24, 20)]


def test_el_total_no_se_cuenta_como_tecnologia(con):
    total = con.execute("SELECT sum(generacion_mwh) FROM gold.fact_generacion_diaria").fetchone()
    assert total == (100,)


def test_calidad_acepta_datos_buenos(con):
    check_quality(con)


def test_el_cambio_de_hora_de_octubre_tiene_25_horas(raw_dir):
    # 25 horas seguidas desde la medianoche española (22:00 UTC del día anterior).
    start = datetime(2026, 10, 24, 22, tzinfo=UTC)
    values = [
        {"value": i, "datetime": (start + timedelta(hours=i)).isoformat()} for i in range(25)
    ]
    payload = {"included": [serie("1001", "PVPC", values)]}
    (raw_dir / "precios" / "2026-10.json").write_text(json.dumps(payload), encoding="utf-8")
    with duckdb.connect() as con:
        transform(con, raw_dir)
        check_quality(con)
        count = con.execute(
            "SELECT count(*) FROM gold.fact_precio_horario WHERE fecha = '2026-10-25'"
        )
        assert count.fetchone() == (25,)


def test_calidad_detecta_una_hora_perdida(con):
    con.execute("DELETE FROM gold.fact_precio_horario WHERE hour(hora_inicio) = 5")
    with pytest.raises(ValueError, match="dias_con_horas_incompletas"):
        check_quality(con)


def test_calidad_detecta_un_nulo(con):
    con.execute("UPDATE gold.fact_generacion_diaria SET generacion_mwh = NULL")
    with pytest.raises(ValueError, match="generacion_nula"):
        check_quality(con)


def test_si_falla_la_calidad_se_conservan_los_datos_anteriores(raw_dir):
    data_dir = raw_dir.parent
    run("2026-01", "2026-01", data_dir, skip_extract=True)
    for file in (raw_dir / "generacion").glob("*.json"):
        file.write_text(file.read_text(encoding="utf-8").replace("60", "999"), encoding="utf-8")
    with pytest.raises(ValueError, match="total_no_cuadra"):
        run("2026-01", "2026-01", data_dir, skip_extract=True)
    with duckdb.connect(str(data_dir / "energia.duckdb")) as con:
        total = con.execute("SELECT sum(generacion_mwh) FROM gold.fact_generacion_diaria")
        assert total.fetchone() == (100,)
