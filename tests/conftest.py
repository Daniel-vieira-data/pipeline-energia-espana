"""Datos inventados y pequeños que comparten los tests."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest


def serie(id_, type_, values, tipo=None):
    return {"id": id_, "type": type_, "attributes": {"type": tipo, "values": values}}


def write_raw(raw: Path) -> Path:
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
    for name, included in payloads.items():
        (raw / name).mkdir(parents=True)
        text = json.dumps({"included": included})
        # El mismo contenido en dos ficheros: simula una descarga duplicada.
        for month in ("2026-01", "2026-01-copia"):
            (raw / name / f"{month}.json").write_text(text, encoding="utf-8")

    # Cambio de hora: 25 horas seguidas desde la medianoche española (22:00 UTC del día anterior).
    start = datetime(2026, 10, 24, 22, tzinfo=UTC)
    values = [{"value": i, "datetime": (start + timedelta(hours=i)).isoformat()} for i in range(25)]
    payload = {"included": [serie("1001", "PVPC", values)]}
    (raw / "precios" / "2026-10.json").write_text(json.dumps(payload), encoding="utf-8")
    return raw


@pytest.fixture
def raw_dir(tmp_path):
    return write_raw(tmp_path / "raw")
