"""CRU TS 4.07 → 24 GeoTIFF со стандартным отклонением T и P помесячно.

Для каждой ячейки 0.5°×0.5° и каждого месяца календаря (1..12) считаем:
  - tmp_std_<MM>.tif: stddev(tmp) по всем годам 1901–2022
  - pre_std_<MM>.tif: stddev(pre) по всем годам 1901–2022

Эти величины используются как «коридор нормы» в климатографе:
mean ± σ (Chart.js error-bars и пунктирные полигоны на круговом).

Использование:
    uv run python -m pipelines.build_climate_variability
"""
from __future__ import annotations

import gzip
import shutil
from pathlib import Path

import numpy as np
import rasterio
import typer
import xarray as xr
from rasterio.transform import from_origin

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "cru_ts"
OUT_DIR = ROOT / "data" / "processed" / "cru_std"

VARS = ["tmp", "pre"]

app = typer.Typer(add_completion=False, help=__doc__)


def _ungzip(src_gz: Path) -> Path:
    """Распаковывает .nc.gz в .nc рядом, возвращает путь к .nc."""
    dst = src_gz.with_suffix("")  # убирает .gz, остаётся .nc
    if dst.exists() and dst.stat().st_size > 1_000_000:
        return dst
    typer.echo(f"  • gunzip {src_gz.name}")
    with gzip.open(src_gz, "rb") as fi, dst.open("wb") as fo:
        shutil.copyfileobj(fi, fo, length=1 << 22)
    return dst


def _compute_stds(var: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Читает все декадные .nc.gz файлы для переменной, конкатенирует
    по time, возвращает (lat, lon, std_per_month).
    """
    gz_files = sorted(RAW_DIR.glob(f"cru_ts4.07.*.{var}.dat.nc.gz"))
    if not gz_files:
        raise typer.BadParameter(f"нет декадных файлов для {var} — запусти download_cru_ts")
    nc_files = [_ungzip(g) for g in gz_files]
    typer.echo(f"  • открываю {len(nc_files)} декадных файлов через open_mfdataset…")
    ds = xr.open_mfdataset(nc_files, combine="by_coords", chunks={"time": 120})
    da = ds[var]
    typer.echo(f"  • временной охват: {da.sizes['time']} шагов")
    # std по группам месяца календаря (12 групп × 122 года).
    grouped = da.groupby("time.month")
    std_da = grouped.std(dim="time", skipna=True, ddof=1).compute()
    std_arr = std_da.values  # (12, lat, lon)
    lat = ds["lat"].values if "lat" in ds else ds["latitude"].values
    lon = ds["lon"].values if "lon" in ds else ds["longitude"].values
    ds.close()
    return lat, lon, std_arr


def _save_geotiffs(var_label: str, lat: np.ndarray, lon: np.ndarray, stds: np.ndarray) -> None:
    """Сохраняет 12 GeoTIFF в OUT_DIR."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    h = len(lat); w = len(lon)
    pixel_lon = abs(lon[1] - lon[0])
    pixel_lat = abs(lat[1] - lat[0])
    # CRU обычно lat возрастает (south→north). GeoTIFF упорядочен north→south,
    # поэтому при необходимости переворачиваем.
    flip = lat[0] < lat[-1]
    transform = from_origin(
        west=float(lon.min() - pixel_lon / 2),
        north=float(lat.max() + pixel_lat / 2),
        xsize=pixel_lon,
        ysize=pixel_lat,
    )
    profile = {
        "driver": "GTiff",
        "height": h, "width": w,
        "count": 1, "dtype": "float32",
        "crs": "EPSG:4326",
        "transform": transform,
        "compress": "DEFLATE",
        "tiled": True,
        "nodata": float(np.nan),
    }
    for m in range(12):
        arr = stds[m].astype("float32")
        if flip:
            arr = np.flipud(arr)
        out = OUT_DIR / f"{var_label}_std_{m + 1:02d}.tif"
        with rasterio.open(out, "w", **profile) as dst:
            dst.write(arr, 1)


@app.command()
def main() -> None:
    for var in VARS:
        try:
            lat, lon, stds = _compute_stds(var)
            _save_geotiffs(var, lat, lon, stds)
            typer.echo(f"  ✓ {var}: 12 std-файлов в {OUT_DIR.relative_to(ROOT)}")
        except Exception as e:
            typer.echo(f"  ⚠ {var}: {e}")


if __name__ == "__main__":
    app()
