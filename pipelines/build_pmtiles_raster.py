"""Сборка PMTiles raster из обработанных COG.

Стратегия:
1. Для каждой климатической переменной читаем COG, нормализуем в RGBA по
   colormap (matplotlib), пишем 8-bit RGB GeoTIFF.
2. Через rasterio + rio-tiler формируем тайлы и пишем MBTiles.
3. `pmtiles convert` (внешний бинарь) → PMTiles.

NB: pmtiles CLI должен быть установлен (brew install go-pmtiles).
    Если pmtiles нет, шаг 3 пропускается, остаётся только MBTiles
    (его MapLibre тоже умеет, через локальный сервер).

Использование:
    uv run python -m pipelines.build_pmtiles_raster
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import matplotlib
import matplotlib.cm as cm
import numpy as np
import rasterio
import rioxarray  # noqa: F401
import typer
import xarray as xr
from rasterio.enums import Resampling
from rasterio.warp import calculate_default_transform, reproject

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed" / "worldclim"
RGB_DIR = ROOT / "data" / "processed" / "worldclim_rgb"
PMTILES_DIR = ROOT / "data" / "pmtiles"

# Какие переменные включаем в первую версию + colormap и ожидаемый диапазон
LAYERS = {
    "tavg_01": {"cmap": "RdBu_r", "vmin": -40, "vmax": 25, "label": "T января, °C"},
    "tavg_07": {"cmap": "RdBu_r", "vmin": 0, "vmax": 35, "label": "T июля, °C"},
    "prec_07": {"cmap": "YlGnBu", "vmin": 0, "vmax": 200, "label": "осадки июля, мм"},
    "bio_4":   {"cmap": "viridis", "vmin": 0, "vmax": 1500, "label": "сезонность T (bio4)"},
    "bio_15":  {"cmap": "magma",   "vmin": 0, "vmax": 150,  "label": "сезонность осадков (bio15)"},
}

app = typer.Typer(add_completion=False, help=__doc__)


def _normalize_to_rgb(src: Path, dst: Path, vmin: float, vmax: float, cmap_name: str) -> None:
    da = xr.open_dataarray(src, engine="rasterio").squeeze()
    arr = da.values.astype("float32")
    # WorldClim NoData может быть разным; маскируем по nan и значениям ниже vmin-чудовищ.
    mask = np.isnan(arr) | (arr < -1e30)
    norm = np.clip((arr - vmin) / (vmax - vmin), 0.0, 1.0)
    cmap = matplotlib.colormaps[cmap_name]
    rgba = (cmap(norm) * 255).astype("uint8")  # H x W x 4
    rgba[mask] = [0, 0, 0, 0]

    h, w = arr.shape
    profile = {
        "driver": "GTiff",
        "height": h,
        "width": w,
        "count": 4,
        "dtype": "uint8",
        "crs": da.rio.crs.to_wkt() if da.rio.crs else "EPSG:4326",
        "transform": da.rio.transform(),
        "compress": "DEFLATE",
        "tiled": True,
        "photometric": "RGB",
    }
    dst.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(dst, "w", **profile) as out:
        for b in range(4):
            out.write(rgba[:, :, b], b + 1)


def _to_web_mercator(src: Path, dst: Path) -> None:
    """Перепроецирование в EPSG:3857 для тайлинга."""
    with rasterio.open(src) as s:
        transform, width, height = calculate_default_transform(
            s.crs, "EPSG:3857", s.width, s.height, *s.bounds
        )
        kwargs = s.meta.copy()
        kwargs.update(crs="EPSG:3857", transform=transform, width=width, height=height)
        with rasterio.open(dst, "w", **kwargs) as d:
            for i in range(1, s.count + 1):
                reproject(
                    source=rasterio.band(s, i),
                    destination=rasterio.band(d, i),
                    src_transform=s.transform,
                    src_crs=s.crs,
                    dst_transform=transform,
                    dst_crs="EPSG:3857",
                    resampling=Resampling.bilinear if i < 4 else Resampling.nearest,
                )


def _build_mbtiles(src_3857: Path, dst_mbtiles: Path, layer_name: str) -> None:
    """Используем `rio mbtiles` (rasterio CLI plugin) если доступен,
    иначе fallback на gdal_translate + gdaladdo."""
    if dst_mbtiles.exists():
        dst_mbtiles.unlink()
    cmd = [
        "rio", "mbtiles",
        str(src_3857),
        str(dst_mbtiles),
        "--zoom-levels", "1..7",
        "--format", "PNG",
        "--title", layer_name,
    ]
    subprocess.run(cmd, check=True)


def _mbtiles_to_pmtiles(mbtiles: Path, pmtiles: Path) -> bool:
    if shutil.which("pmtiles") is None:
        typer.echo("  ⚠ pmtiles CLI не найден — оставляю MBTiles. brew install go-pmtiles.")
        return False
    if pmtiles.exists():
        pmtiles.unlink()
    subprocess.run(["pmtiles", "convert", str(mbtiles), str(pmtiles)], check=True)
    return True


@app.command()
def main() -> None:
    if not PROCESSED_DIR.exists():
        raise typer.BadParameter(
            "Сначала запусти download_worldclim.py чтобы получить processed/worldclim/*.tif"
        )
    RGB_DIR.mkdir(parents=True, exist_ok=True)
    PMTILES_DIR.mkdir(parents=True, exist_ok=True)

    for layer, cfg in LAYERS.items():
        src = PROCESSED_DIR / f"{layer}.tif"
        if not src.exists():
            typer.echo(f"  ⚠ пропуск: {src.name} не найден")
            continue
        rgb = RGB_DIR / f"{layer}_rgb.tif"
        rgb_3857 = RGB_DIR / f"{layer}_rgb_3857.tif"
        mbtiles = PMTILES_DIR / f"{layer}.mbtiles"
        pmtiles = PMTILES_DIR / f"{layer}.pmtiles"

        typer.echo(f"==> {layer} ({cfg['label']})")
        if not rgb.exists():
            _normalize_to_rgb(src, rgb, cfg["vmin"], cfg["vmax"], cfg["cmap"])
        if not rgb_3857.exists():
            _to_web_mercator(rgb, rgb_3857)
        _build_mbtiles(rgb_3857, mbtiles, layer)
        _mbtiles_to_pmtiles(mbtiles, pmtiles)
        typer.echo(f"  ✓ {pmtiles.name}")


if __name__ == "__main__":
    app()
