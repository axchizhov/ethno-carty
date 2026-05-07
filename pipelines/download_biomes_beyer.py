"""Beyer et al. 2020 — глобальные палеобиомы (BIOME4) за последние 120 kyr.

Источник: Beyer R., Krapp M., Manica A. (2020) "High-resolution terrestrial
climate, bioclimate and vegetation for the last 120,000 years",
Scientific Data 7:236. doi:10.1038/s41597-020-0552-1
Данные: https://figshare.com/articles/dataset/LateQuaternary_Environment_nc/12293345
        Direct DL: https://ndownloader.figshare.com/files/22659026
        Размер: 1.33 ГБ NetCDF (LateQuaternary_Environment.nc).
        Лицензия: CC-BY 4.0.

Содержит переменные `biome` (классификация BIOME4, 28 классов) на сетке
0.5° глобально, временные срезы каждые 1000 лет за последние 120 kyr.
Берём только последние 22 kyr (синхронно с CHELSA-TraCE21k и нашей
TIME_AXIS).

Pipeline:
1. Скачать .nc один раз в data/raw/biomes_beyer/.
2. Для каждого стопа TIME_AXIS найти ближайший Beyer-срез по времени и
   вырезать 2D-биом-слой → GeoTIFF в data/processed/biomes_beyer/<year_ce>.tif.

Использование:
    uv run python -m pipelines.download_biomes_beyer
    uv run python -m pipelines.download_biomes_beyer --skip-download  # если .nc уже есть
"""
from __future__ import annotations

from pathlib import Path

import httpx
import numpy as np
import rasterio
import typer
import xarray as xr
from rasterio.transform import from_origin

from pipelines.time_axis import TIME_AXIS, folder_label

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "biomes_beyer"
PROCESSED_DIR = ROOT / "data" / "processed" / "biomes_beyer"

URL = "https://ndownloader.figshare.com/files/22659026"
NC_NAME = "LateQuaternary_Environment.nc"

app = typer.Typer(add_completion=False, help=__doc__)


def _download(url: str, dst: Path) -> None:
    if dst.exists() and dst.stat().st_size > 1_000_000_000:
        typer.echo(f"  • кэш: {dst.name} ({dst.stat().st_size / 1e9:.2f} ГБ)")
        return
    typer.echo(f"  • качаю {url} → {dst} (~1.3 ГБ)")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with httpx.stream("GET", url, follow_redirects=True, timeout=1800.0) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        done = 0
        with dst.open("wb") as f:
            for chunk in r.iter_bytes(chunk_size=4 << 20):
                f.write(chunk)
                done += len(chunk)
                if total:
                    pct = 100 * done / total
                    typer.echo(f"\r    {pct:5.1f}% ({done / 1e6:.0f} МБ)", nl=False)
        typer.echo("")


def _slice_time_to_year_ce(slice_value: float) -> int:
    """Beyer time coordinate — годы BP (negative для будущего; positive для прошлого).
    Конвертируем в year_ce: year_ce = 1950 - bp_years (Beyer baseline = 1950 CE).
    """
    return int(round(1950 - slice_value))


def _write_geotiff(arr: np.ndarray, lat: np.ndarray, lon: np.ndarray, out: Path) -> None:
    """Сохранить 2D массив биомов как GeoTIFF (Byte, EPSG:4326)."""
    h, w = arr.shape
    # transform: from upper-left
    pixel_lon = abs(lon[1] - lon[0])
    pixel_lat = abs(lat[1] - lat[0])
    transform = from_origin(
        west=float(lon[0] - pixel_lon / 2),
        north=float(lat[0] + pixel_lat / 2) if lat[0] > lat[-1] else float(lat[-1] + pixel_lat / 2),
        xsize=pixel_lon,
        ysize=pixel_lat,
    )
    # Если lat возрастает (south→north), нужно перевернуть raster (GeoTIFF упорядочен north→south)
    if lat[0] < lat[-1]:
        arr = np.flipud(arr)
    profile = {
        "driver": "GTiff",
        "height": h, "width": w,
        "count": 1, "dtype": "uint8",
        "crs": "EPSG:4326",
        "transform": transform,
        "compress": "DEFLATE",
        "tiled": True,
        "nodata": 0,
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(out, "w", **profile) as dst:
        dst.write(arr.astype("uint8"), 1)


@app.command()
def main(skip_download: bool = typer.Option(False, "--skip-download", help="не качать заново если .nc уже есть")) -> None:
    nc_path = RAW_DIR / NC_NAME
    if not skip_download:
        _download(URL, nc_path)
    if not nc_path.exists():
        raise typer.BadParameter(f"{nc_path} не найден")

    typer.echo(f"  • открываю {nc_path.name} ({nc_path.stat().st_size / 1e9:.2f} ГБ)…")
    # Beyer 2020 хранит time как `years since present` — кастомный unit,
    # xarray default decode не понимает. Открываем с decode_times=False
    # и интерпретируем сами.
    ds = xr.open_dataset(nc_path, decode_times=False)
    typer.echo(f"  • переменные: {list(ds.data_vars)[:20]}")
    typer.echo(f"  • размерности: {dict(ds.sizes)}")

    if "biome" not in ds.data_vars:
        typer.echo(f"  ⚠ переменной 'biome' не найдено. Доступны: {list(ds.data_vars)}")
        return

    # Выясняем какая координата времени и в каком формате
    biome = ds["biome"]
    time_dim_name = None
    for dim_name in biome.dims:
        if "time" in dim_name.lower() or dim_name.lower() in {"age", "ka_bp", "ky_bp"}:
            time_dim_name = dim_name
            break
    if not time_dim_name:
        typer.echo(f"  ⚠ не нашёл time-координату в biome.dims = {biome.dims}")
        return

    time_values = ds[time_dim_name].values
    time_units = ds[time_dim_name].attrs.get("units", "")
    typer.echo(f"  • time '{time_dim_name}': units='{time_units}', диапазон {time_values.min():.0f} … {time_values.max():.0f}, шагов {len(time_values)}")

    # Beyer 2020: units = 'years since present', reference = 1950 CE.
    # «present» = 1950 CE (стандарт BP). Положительные значения = в прошлом.
    # Если values отрицательные — current/будущее (не должно быть в Beyer).
    multiplier = 1  # values уже в годах

    # Найти координаты lat / lon
    lat = ds["latitude"].values if "latitude" in ds else ds["lat"].values
    lon = ds["longitude"].values if "longitude" in ds else ds["lon"].values
    typer.echo(f"  • грид: {len(lat)} × {len(lon)} (lat × lon)")

    # Для каждого стопа TIME_AXIS — найти ближайший срез.
    # Beyer time storage: 'years since present', где present = 1950 CE и
    # negative = в прошлом. Значит, time_value = year_ce - 1950.
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    written = 0
    for year_ce, _timestep in TIME_AXIS:
        target = (year_ce - 1950) * multiplier
        idx = int(np.argmin(np.abs(time_values - target)))
        actual_time = float(time_values[idx])
        actual_year_ce = int(round(1950 + actual_time / multiplier))
        delta = abs(actual_year_ce - year_ce)

        # Извлекаем 2D срез
        slice_2d = biome.isel({time_dim_name: idx}).values
        if slice_2d.ndim != 2:
            typer.echo(f"  ⚠ {year_ce}: получили {slice_2d.ndim}D, ожидался 2D")
            continue

        # Заменяем NaN на 0 (nodata)
        if np.issubdtype(slice_2d.dtype, np.floating):
            slice_2d = np.where(np.isnan(slice_2d), 0, slice_2d).astype("uint8")
        else:
            slice_2d = slice_2d.astype("uint8")

        out_path = PROCESSED_DIR / f"{folder_label(year_ce)}.tif"
        _write_geotiff(slice_2d, lat, lon, out_path)
        typer.echo(f"  ✓ {year_ce} CE → ближайший Beyer-срез {actual_year_ce} CE (Δ={delta} лет), {out_path.name} ({out_path.stat().st_size / 1e3:.0f} КБ)")
        written += 1

    typer.echo(f"  • готово: {written}/{len(TIME_AXIS)} срезов записано")


if __name__ == "__main__":
    app()
