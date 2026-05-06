"""WWF / RESOLVE Ecoregions 2017 — глобальные биомы (Olson 2001 + обновления).

Источник: https://storage.googleapis.com/teow2016/Ecoregions2017.zip
~50 MB shapefile, ~847 экорегионов, 14 классов биомов. CC-BY 4.0.

Конвертирует в data/processed/biomes.geojson с упрощённой геометрией для
размещения в vectors.pmtiles как контекстный слой.

Использование:
    uv run python -m pipelines.download_biomes_wwf
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import geopandas as gpd
import httpx
import typer
from shapely.geometry import box

from pipelines.bbox import BBOX

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "biomes_wwf"
PROCESSED = ROOT / "data" / "processed" / "biomes.geojson"

URL = "https://storage.googleapis.com/teow2016/Ecoregions2017.zip"

app = typer.Typer(add_completion=False, help=__doc__)


def _download(url: str, dst: Path) -> None:
    if dst.exists() and dst.stat().st_size > 1_000_000:
        typer.echo(f"  • кэш: {dst.name}")
        return
    typer.echo(f"  • качаю {url} → {dst}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with httpx.stream("GET", url, follow_redirects=True, timeout=300.0) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        done = 0
        with dst.open("wb") as f:
            for chunk in r.iter_bytes(chunk_size=1 << 20):
                f.write(chunk)
                done += len(chunk)
                if total:
                    pct = 100 * done / total
                    typer.echo(f"\r    {pct:5.1f}%", nl=False)
        typer.echo("")


def _unzip(src: Path, dst_dir: Path) -> Path:
    dst_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(src) as z:
        z.extractall(dst_dir)
    # Найдём .shp
    for shp in dst_dir.rglob("*.shp"):
        return shp
    raise RuntimeError(f"shapefile не найден в {dst_dir}")


@app.command()
def main() -> None:
    PROCESSED.parent.mkdir(parents=True, exist_ok=True)
    zip_path = RAW_DIR / "Ecoregions2017.zip"
    _download(URL, zip_path)
    shp = _unzip(zip_path, RAW_DIR / "Ecoregions2017")
    typer.echo(f"  • читаю {shp.name}")
    gdf = gpd.read_file(shp)
    typer.echo(f"  • записей: {len(gdf)}")
    typer.echo(f"  • поля: {list(gdf.columns)[:12]}")

    # Клипинг к глобальному bbox для согласованности с другими пайплайнами.
    if BBOX.west > -180 or BBOX.east < 180 or BBOX.south > -90 or BBOX.north < 90:
        clip = box(BBOX.west, BBOX.south, BBOX.east, BBOX.north)
        gdf = gpd.clip(gdf, clip)

    # Упрощение геометрии для тайлинга — 0.05° (~5 км) достаточно для уровня zoom 1-7.
    gdf["geometry"] = gdf.geometry.simplify(0.05, preserve_topology=True)

    # Оставляем только нужные поля; data_source — natural_earth-style фиксированный.
    KEEP = {"BIOME_NUM", "BIOME_NAME", "ECO_NAME", "REALM", "NNH_NAME", "ECO_ID"}
    available = [c for c in KEEP if c in gdf.columns]
    out_features = []
    skipped = 0
    for _, row in gdf.iterrows():
        if row.geometry is None or row.geometry.is_empty:
            skipped += 1
            continue
        props: dict = {"data_source": "academic", "source_short": "RESOLVE Ecoregions 2017 (Dinerstein et al.); Olson 2001"}
        for col in available:
            v = row[col]
            if v is None:
                continue
            try:
                if isinstance(v, float) and (v != v):
                    continue
                props[col] = v if isinstance(v, (str, int, float, bool)) else str(v)
            except Exception:
                continue
        out_features.append({
            "type": "Feature",
            "geometry": json.loads(gpd.GeoSeries([row.geometry]).to_json())["features"][0]["geometry"],
            "properties": props,
        })
    PROCESSED.write_text(
        json.dumps({"type": "FeatureCollection", "features": out_features}, ensure_ascii=False)
    )
    size_mb = PROCESSED.stat().st_size / 1e6
    typer.echo(f"  ✓ {PROCESSED.relative_to(ROOT)}  ({size_mb:.1f} МБ, {len(out_features)} объектов; пустых: {skipped})")


if __name__ == "__main__":
    app()
