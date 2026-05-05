"""Скачивание исторических объектов с OpenStreetMap через Overpass API.

Тянет точки/полигоны с тегами historic=archaeological_site|fort|ruins|memorial
по bbox. Сохраняет как GeoJSON.

Использование:
    uv run python -m pipelines.download_osm_historic
"""
from __future__ import annotations

import json
from pathlib import Path

import time

import httpx
import typer

from pipelines.bbox import BBOX

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "catalog" / "raw"

OVERPASS_URLS = [
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
]
TAGS = ["archaeological_site", "fort"]

app = typer.Typer(add_completion=False, help=__doc__)


def _build_query(west: float, south: float, east: float, north: float) -> str:
    bbox = f"{south},{west},{north},{east}"
    parts = []
    for tag in TAGS:
        parts.append(f'  node["historic"="{tag}"]({bbox});')
        parts.append(f'  way["historic"="{tag}"]({bbox});')
    return f"""
    [out:json][timeout:240];
    (
{chr(10).join(parts)}
    );
    out center tags;
    """


def _query_chunk(west: float, south: float, east: float, north: float) -> list[dict]:
    last_err: Exception | None = None
    body = {"data": _build_query(west, south, east, north)}
    for url in OVERPASS_URLS:
        try:
            r = httpx.post(url, data=body, timeout=300.0)
            r.raise_for_status()
            data = r.json()
            return data.get("elements", [])
        except Exception as ex:  # noqa: BLE001
            typer.echo(f"   ✗ {url}: {type(ex).__name__}")
            last_err = ex
            continue
    raise RuntimeError(f"Все зеркала Overpass недоступны: {last_err}")


def _stripes(west: float, east: float, n: int) -> list[tuple[float, float]]:
    step = (east - west) / n
    return [(west + i * step, west + (i + 1) * step) for i in range(n)]


def _query() -> dict:
    elements: list[dict] = []
    seen: set[str] = set()
    # 2D-grid: ~18 полос по долготе × 4 по широте → 72 запроса с маленьким bbox.
    # Это безопасно для timeout даже при глобальном охвате.
    lon_n = max(1, int(round((BBOX.east - BBOX.west) / 20)))
    lat_n = max(1, int(round((BBOX.north - BBOX.south) / 36)))
    for w, e in _stripes(BBOX.west, BBOX.east, lon_n):
        for s, n in _stripes(BBOX.south, BBOX.north, lat_n):
            typer.echo(f"==> Overpass: lon {w:.0f}…{e:.0f}°, lat {s:.0f}…{n:.0f}°")
            try:
                chunk = _query_chunk(w, s, e, n)
            except Exception as ex:  # noqa: BLE001
                typer.echo(f"   ✗ полоса упала: {ex}")
                continue
            typer.echo(f"   ↓ {len(chunk)} элементов")
            for el in chunk:
                key = f"{el['type']}/{el['id']}"
                if key in seen:
                    continue
                seen.add(key)
                elements.append(el)
            time.sleep(0.8)
    return {"elements": elements}


def _to_geojson(elements: list[dict]) -> dict:
    features = []
    for el in elements:
        if el["type"] == "node":
            lon, lat = el["lon"], el["lat"]
        elif "center" in el:
            lon, lat = el["center"]["lon"], el["center"]["lat"]
        else:
            continue
        tags = el.get("tags", {})
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {
                    "osm_id": f"{el['type']}/{el['id']}",
                    "historic": tags.get("historic", ""),
                    "name": tags.get("name", ""),
                    "name_ru": tags.get("name:ru", ""),
                    "name_en": tags.get("name:en", ""),
                    "start_date": tags.get("start_date", ""),
                    "end_date": tags.get("end_date", ""),
                    "wikidata": tags.get("wikidata", ""),
                    "wikipedia": tags.get("wikipedia", ""),
                    "description": tags.get("description", ""),
                },
            }
        )
    return {"type": "FeatureCollection", "features": features}


@app.command()
def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    data = _query()
    typer.echo(f"  ↓ {len(data['elements'])} элементов")
    gj = _to_geojson(data["elements"])
    out = RAW_DIR / "osm_historic.geojson"
    out.write_text(json.dumps(gj, ensure_ascii=False, indent=2))
    typer.echo(f"  ✓ {len(gj['features'])} точек → {out.relative_to(ROOT)}")


if __name__ == "__main__":
    app()
