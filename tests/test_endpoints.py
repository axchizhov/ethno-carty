"""Smoke-тесты серверных endpoint'ов FastAPI.

Не запускают live-сервер: используют TestClient напрямую.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def client() -> TestClient:
    from server.app import app
    return TestClient(app)


def test_chronologies(client: TestClient) -> None:
    r = client.get("/chronologies")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    # universal — обязательная хронология.
    ids = {c.get("id") for c in data}
    assert "universal" in ids


def test_eras_legacy(client: TestClient) -> None:
    r = client.get("/eras")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert any("id" in e for e in data)


def test_time_axis(client: TestClient) -> None:
    r = client.get("/time_axis")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 15
    # Каждый стоп — словарь с year_ce, timestep, label, has_data.
    keys = {"year_ce", "timestep", "label", "has_data"}
    for stop in data:
        assert keys.issubset(stop.keys())
    # 1990 — последний стоп с has_data=True (fallback на WorldClim).
    assert data[-1]["year_ce"] == 1990
    assert data[-1]["has_data"] is True


def test_climatograph_modern(client: TestClient) -> None:
    """Современный климатограф — обязательно работает (есть WorldClim)."""
    r = client.get("/climatograph?lat=55.75&lon=37.62&era=kievan_rus")
    if r.status_code == 503:
        pytest.skip("WorldClim не подготовлен")
    assert r.status_code == 200
    data = r.json()
    assert "t_celsius" in data and len(data["t_celsius"]) == 12
    assert "p_mm" in data and len(data["p_mm"]) == 12
    assert "source" in data


def test_climatograph_paleo_year_ce(client: TestClient) -> None:
    """Палео-режим: с year_ce — сервер либо возвращает CHELSA-данные,
    либо falls back на WorldClim (если monthly tas/pr не скачаны)."""
    r = client.get("/climatograph?lat=55.75&lon=37.62&era=kievan_rus&year_ce=-4000")
    if r.status_code == 503:
        pytest.skip("WorldClim не подготовлен")
    assert r.status_code == 200
    data = r.json()
    assert "t_celsius" in data
    assert "source" in data


def test_paleo_bio(client: TestClient) -> None:
    """/paleo_bio: 4 переменных bio для year_ce из CHELSA-TraCE21k."""
    paleo_dir = ROOT / "data" / "processed" / "chelsa_trace21k" / "-4000"
    if not paleo_dir.exists():
        pytest.skip("CHELSA-TraCE21k -4000 не скачан")
    r = client.get("/paleo_bio?lat=55.75&lon=37.62&year_ce=-4000")
    assert r.status_code == 200
    data = r.json()
    assert data["year_ce"] == -4000
    for var in ("bio_1", "bio_4", "bio_12", "bio_15"):
        assert var in data


def test_biome_beyer(client: TestClient) -> None:
    """/biome_beyer: код BIOME4 в точке для year_ce."""
    beyer_dir = ROOT / "data" / "processed" / "biomes_beyer"
    if not beyer_dir.exists():
        pytest.skip("Beyer 2020 палеобиомы не скачаны")
    r = client.get("/biome_beyer?lat=55.75&lon=37.62&year_ce=-19000")
    assert r.status_code == 200
    data = r.json()
    assert data["year_ce"] == -19000
    # BIOME4 коды от 0 до 28; для большинства точек суши — int >= 1.
    code = data.get("biome_code")
    assert code is None or (isinstance(code, int) and 0 <= code <= 28)


def test_paleo_bio_fallback(client: TestClient) -> None:
    """Океан: /paleo_bio должен вернуть null для всех bio."""
    paleo_dir = ROOT / "data" / "processed" / "chelsa_trace21k" / "-4000"
    if not paleo_dir.exists():
        pytest.skip("CHELSA-TraCE21k -4000 не скачан")
    # Точка посреди Тихого океана.
    r = client.get("/paleo_bio?lat=0&lon=-150&year_ce=-4000")
    assert r.status_code == 200
    data = r.json()
    # Океан — все bio nodata.
    assert all(data[v] is None for v in ("bio_1", "bio_4", "bio_12", "bio_15"))
