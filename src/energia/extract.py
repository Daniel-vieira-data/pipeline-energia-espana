"""EXTRACT: descarga la API de Red Eléctrica y guarda el JSON tal cual llega (capa bronze)."""

import json
from calendar import monthrange
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

BASE_URL = "https://apidatos.ree.es/es/datos"
DATASETS = {
    "precios": ("mercados/precios-mercados-tiempo-real", "hour"),
    "generacion": ("generacion/estructura-generacion", "day"),
}


def months_between(start: str, end: str) -> list[str]:
    """Lista de meses 'YYYY-MM' entre start y end, ambos incluidos."""
    year, month = map(int, start.split("-"))
    end_year, end_month = map(int, end.split("-"))
    months = []
    while (year, month) <= (end_year, end_month):
        months.append(f"{year}-{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return months


def build_session() -> requests.Session:
    """Sesión HTTP que reintenta sola los fallos temporales, esperando cada vez más."""
    retry = Retry(total=4, backoff_factor=1, status_forcelist=[429, 500, 502, 503, 504])
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    return session


def extract_month(dataset: str, month: str, raw_dir: Path) -> Path:
    """Descarga un mes. Repetirlo sobrescribe el mismo fichero: nunca duplica datos."""
    path, granularity = DATASETS[dataset]
    last_day = monthrange(*map(int, month.split("-")))[1]
    params = {
        "start_date": f"{month}-01T00:00",
        "end_date": f"{month}-{last_day}T23:59",
        "time_trunc": granularity,
    }
    with build_session() as session:
        response = session.get(f"{BASE_URL}/{path}", params=params, timeout=30)
        response.raise_for_status()
        payload = response.json()

    if not payload.get("included"):
        raise ValueError(f"La API no devolvió datos de {dataset} para {month}")

    target = raw_dir / dataset / f"{month}.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return target


def extract(start: str, end: str, raw_dir: Path) -> list[Path]:
    """Descarga todos los meses, con 4 peticiones a la vez para no saturar la API."""
    jobs = [(dataset, month) for dataset in DATASETS for month in months_between(start, end)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        return list(pool.map(lambda job: extract_month(*job, raw_dir), jobs))
