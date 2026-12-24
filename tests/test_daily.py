"""Tests de la ejecución diaria, sin internet."""

from datetime import date

import duckdb
import pytest
import requests

from energia import daily


@pytest.fixture
def con():
    con = duckdb.connect()
    con.execute("CREATE SCHEMA gold")
    con.execute(
        "CREATE TABLE gold.fact_precio_horario AS SELECT * FROM (VALUES "
        "('pvpc', DATE '2026-01-01', 100.0), ('pvpc', DATE '2026-01-01', 200.0), "
        "('spot', DATE '2026-01-01', 50.0), ('spot', DATE '2026-01-02', 70.0)"
        ") t(mercado, fecha, precio_eur_mwh)"
    )
    con.execute(
        "CREATE TABLE gold.fact_generacion_diaria AS SELECT * FROM (VALUES "
        "(DATE '2026-01-01', 1, 60.0), (DATE '2026-01-01', 2, 40.0)"
        ") t(fecha, tecnologia_id, generacion_mwh)"
    )
    con.execute(
        "CREATE TABLE gold.dim_tecnologia AS SELECT * FROM (VALUES (1, true), (2, false)"
        ") t(tecnologia_id, es_renovable)"
    )
    yield con
    con.close()


def test_el_ultimo_dia_del_mes_pide_tambien_el_siguiente():
    assert daily.recent_months(date(2026, 12, 31)) == ["2026-11", "2026-12", "2027-01"]
    assert daily.recent_months(date(2026, 12, 24)) == ["2026-11", "2026-12"]


def test_un_fallo_solo_se_tolera_en_un_mes_recien_empezado(monkeypatch, tmp_path):
    def fails_in_january(dataset, month, raw_dir):
        if month == "2027-01":
            raise requests.HTTPError("502")

    monkeypatch.setattr(daily, "extract_month", fails_in_january)
    daily.extract_recent(date(2027, 1, 1), tmp_path)
    with pytest.raises(requests.HTTPError):
        daily.extract_recent(date(2027, 1, 15), tmp_path)


def test_resumen_calcula_y_deja_vacio_lo_no_publicado(con, tmp_path):
    target = tmp_path / "diario.csv"
    assert daily.update_summary(con, target) == 2
    lines = target.read_text(encoding="utf-8").splitlines()
    assert lines[1] == "2026-01-01,150.0,100.0,200.0,50.0,100,60.0"
    assert lines[2] == "2026-01-02,,,,70.0,,"


def test_repetir_no_cambia_nada_y_conserva_el_historico(con, tmp_path):
    target = tmp_path / "diario.csv"
    daily.update_summary(con, target)
    before = target.read_text(encoding="utf-8")
    assert daily.update_summary(con, target) == 0
    con.execute("DELETE FROM gold.fact_generacion_diaria")
    con.execute("DELETE FROM gold.fact_precio_horario WHERE fecha = '2026-01-01'")
    assert daily.update_summary(con, target) == 0
    assert target.read_text(encoding="utf-8") == before
