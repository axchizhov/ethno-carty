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
DEM_DIR = ROOT / "data" / "processed" / "dem"
CHELSA_PALEO_DIR = ROOT / "data" / "processed" / "chelsa_trace21k"
RGB_DIR = ROOT / "data" / "processed" / "worldclim_rgb"
PMTILES_DIR = ROOT / "data" / "pmtiles"

# Climate-слои + colormap и ожидаемый диапазон.
# Палитры:
#   RdBu_r — diverging, для T (синий-холодно, красный-жарко)
#   YlGnBu — sequential, для осадков (белый-сухо → синий-влажно)
#   viridis/magma/inferno — категориальные/индексные
LAYERS = {
    # Базовые
    "tavg_01": {"cmap": "RdBu_r", "vmin": -40,   "vmax": 30,   "label": "T января, °C"},
    "tavg_07": {"cmap": "RdBu_r", "vmin": 0,     "vmax": 40,   "label": "T июля, °C"},
    "prec_07": {"cmap": "YlGnBu", "vmin": 0,     "vmax": 250,  "label": "осадки июля, мм"},
    # Bio (Hijmans)
    "bio_1":   {"cmap": "RdBu_r", "vmin": -20,   "vmax": 30,   "label": "среднегодовая T, °C"},
    "bio_4":   {"cmap": "viridis","vmin": 0,     "vmax": 1500, "label": "сезонность T"},
    "bio_5":   {"cmap": "RdBu_r", "vmin": -10,   "vmax": 45,   "label": "T самого тёплого месяца, °C"},
    "bio_6":   {"cmap": "RdBu_r", "vmin": -50,   "vmax": 20,   "label": "T самого холодного месяца, °C"},
    "bio_7":   {"cmap": "viridis","vmin": 5,     "vmax": 70,   "label": "годовой размах T, °C"},
    "bio_8":   {"cmap": "RdBu_r", "vmin": -30,   "vmax": 35,   "label": "T влажного квартала, °C"},
    "bio_9":   {"cmap": "RdBu_r", "vmin": -30,   "vmax": 35,   "label": "T сухого квартала, °C"},
    "bio_10":  {"cmap": "RdBu_r", "vmin": -10,   "vmax": 35,   "label": "T тёплого квартала, °C"},
    "bio_11":  {"cmap": "RdBu_r", "vmin": -50,   "vmax": 30,   "label": "T холодного квартала, °C"},
    "bio_12":  {"cmap": "YlGnBu", "vmin": 0,     "vmax": 3000, "label": "годовые осадки, мм"},
    "bio_13":  {"cmap": "YlGnBu", "vmin": 0,     "vmax": 700,  "label": "осадки влажного месяца, мм"},
    "bio_14":  {"cmap": "YlGnBu", "vmin": 0,     "vmax": 100,  "label": "осадки сухого месяца, мм"},
    "bio_15":  {"cmap": "magma",  "vmin": 0,     "vmax": 200,  "label": "сезонность осадков"},
    "bio_16":  {"cmap": "YlGnBu", "vmin": 0,     "vmax": 1500, "label": "осадки влажного квартала, мм"},
    "bio_17":  {"cmap": "YlGnBu", "vmin": 0,     "vmax": 300,  "label": "осадки сухого квартала, мм"},
    "bio_18":  {"cmap": "YlGnBu", "vmin": 0,     "vmax": 1500, "label": "осадки тёплого квартала, мм"},
    "bio_19":  {"cmap": "YlGnBu", "vmin": 0,     "vmax": 1500, "label": "осадки холодного квартала, мм"},
    # Сельхоз
    "gdd10":   {"cmap": "inferno","vmin": 0,     "vmax": 6000, "label": "∑T акт., GDD>10°C"},
    "veg_days":{"cmap": "viridis","vmin": 0,     "vmax": 365,  "label": "длина вегетационного периода, дней"},
    "aridity": {"cmap": "BrBG",   "vmin": 0,     "vmax": 2,    "label": "индекс аридности P/PET"},
    # Рельеф (GMTED2010 30 arc-sec)
    "elevation": {"cmap": "terrain", "vmin": -500, "vmax": 5000, "label": "высота, м",     "src_dir": DEM_DIR},
    "slope":     {"cmap": "magma",   "vmin": 0,    "vmax": 30,   "label": "крутизна склона, °", "src_dir": DEM_DIR},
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


# Маппинг из имён WorldClim (bio_1, bio_4, bio_12, bio_15) в имена CHELSA-TraCE21k
# (bio01, bio04, bio12, bio15) для палео-режима.
PALEO_BIO_MAP = {
    "bio_1":  "bio01",
    "bio_4":  "bio04",
    "bio_12": "bio12",
    "bio_15": "bio15",
}


@app.command(name="paleo")
def paleo() -> None:
    """Собирает PMTiles для всех скачанных CHELSA-TraCE21k палео-стопов.

    Для каждой папки data/processed/chelsa_trace21k/<year_ce>/ с нужными
    bio-файлами создаётся соответствующий <wc_name>_paleo_<year_ce>.pmtiles
    с теми же cmap/vmin/vmax что и для WorldClim-аналога.
    """
    if not CHELSA_PALEO_DIR.exists():
        typer.echo(f"  ⚠ {CHELSA_PALEO_DIR} не найден; запусти download_chelsa_trace21k")
        return
    RGB_DIR.mkdir(parents=True, exist_ok=True)
    PMTILES_DIR.mkdir(parents=True, exist_ok=True)

    stops = sorted(
        (int(d.name) for d in CHELSA_PALEO_DIR.iterdir() if d.is_dir() and d.name.lstrip("-").isdigit()),
    )
    typer.echo(f"  ⇒ {len(stops)} палео-стопов: {stops}")

    for year_ce in stops:
        stop_dir = CHELSA_PALEO_DIR / str(year_ce)
        for wc_name, paleo_name in PALEO_BIO_MAP.items():
            cfg = LAYERS.get(wc_name)
            if cfg is None:
                continue
            src = stop_dir / f"{paleo_name}.tif"
            if not src.exists():
                continue
            tag = f"{wc_name}_paleo_{year_ce}"
            rgb = RGB_DIR / f"{tag}_rgb.tif"
            rgb_3857 = RGB_DIR / f"{tag}_rgb_3857.tif"
            mbtiles = PMTILES_DIR / f"{tag}.mbtiles"
            pmtiles = PMTILES_DIR / f"{tag}.pmtiles"
            if pmtiles.exists() and pmtiles.stat().st_mtime >= src.stat().st_mtime:
                typer.echo(f"  • {tag}: пропуск (актуальные)")
                continue
            typer.echo(f"==> {tag} ({cfg['label']})")
            if not rgb.exists():
                _normalize_to_rgb(src, rgb, cfg["vmin"], cfg["vmax"], cfg["cmap"])
            if not rgb_3857.exists():
                _to_web_mercator(rgb, rgb_3857)
            _build_mbtiles(rgb_3857, mbtiles, tag)
            _mbtiles_to_pmtiles(mbtiles, pmtiles)
            typer.echo(f"  ✓ {pmtiles.name}")


@app.command()
def main() -> None:
    if not PROCESSED_DIR.exists():
        raise typer.BadParameter(
            "Сначала запусти download_worldclim.py чтобы получить processed/worldclim/*.tif"
        )
    RGB_DIR.mkdir(parents=True, exist_ok=True)
    PMTILES_DIR.mkdir(parents=True, exist_ok=True)

    for layer, cfg in LAYERS.items():
        src_dir = cfg.get("src_dir") or PROCESSED_DIR
        src = src_dir / f"{layer}.tif"
        if not src.exists():
            typer.echo(f"  ⚠ пропуск: {src} не найден")
            continue
        rgb = RGB_DIR / f"{layer}_rgb.tif"
        rgb_3857 = RGB_DIR / f"{layer}_rgb_3857.tif"
        mbtiles = PMTILES_DIR / f"{layer}.mbtiles"
        pmtiles = PMTILES_DIR / f"{layer}.pmtiles"

        # Skip if pmtiles already exists и свежее src
        if pmtiles.exists() and pmtiles.stat().st_mtime >= src.stat().st_mtime:
            typer.echo(f"  • {layer}: пропуск (pmtiles актуальны)")
            continue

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
