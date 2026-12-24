"""Tests de la página web con datos inventados."""

import duckdb
import pytest

from energia.site import build_site, read_days, read_hours


@pytest.fixture
def database(tmp_path):
    path = tmp_path / "test.duckdb"
    with duckdb.connect(str(path)) as con:
        con.execute("SET TimeZone = 'Europe/Madrid'")
        con.execute("CREATE SCHEMA gold")
        # Media del día: 200. Una hora muy barata, una igual a la media y una muy cara.
        con.execute(
            "CREATE TABLE gold.fact_precio_horario AS "
            "SELECT 'pvpc' AS mercado, h::TIMESTAMPTZ AS hora_inicio, h::DATE AS fecha, "
            "p::DOUBLE AS precio_eur_mwh FROM (VALUES "
            "(TIMESTAMP '2026-01-01 00:00', 999), (TIMESTAMP '2026-01-02 03:00', 50), "
            "(TIMESTAMP '2026-01-02 12:00', 200), (TIMESTAMP '2026-01-02 21:00', 350)) t(h, p)"
        )
    return path


@pytest.fixture
def summary(tmp_path):
    path = tmp_path / "diario.csv"
    path.write_text(
        "fecha,pvpc_medio_eur_mwh,renovable_pct\n2026-01-01,100.5,60\n2026-01-02,,\n",
        encoding="utf-8",
    )
    return path


def test_solo_usa_el_ultimo_dia_y_la_hora_espanola(database):
    assert [row["hora"] for row in read_hours(database)] == ["03:00", "12:00", "21:00"]


def test_clasifica_cada_hora_segun_la_media_del_dia(database):
    assert [row["nivel"] for row in read_hours(database)] == ["cheap", "normal", "expensive"]


def test_lo_no_publicado_no_se_convierte_en_cero(summary):
    assert read_days(summary)[1] == {"fecha": "2026-01-02", "pvpc": None, "renovable": None}


def test_la_pagina_lleva_los_datos_dentro(database, summary, tmp_path):
    html = build_site(database, summary, tmp_path / "site").read_text(encoding="utf-8")
    assert "/*DATA*/null" not in html
    assert '"eur_kwh":0.35' in html
