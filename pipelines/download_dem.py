"""GMTED2010 mn30 — глобальный DEM 30 arc-sec (~1 км) для рельефа.

Источник: USGS, https://www.usgs.gov/coastal-changes-and-impacts/gmted2010
Файл: mn30_grd.zip (~270 MB) — ESRI ArcInfo Grid с mean elevation.
Public domain.

(Изначально предполагался ETOPO 2022 60s от NOAA, но их Thredds-сервер
часто возвращает 503; GMTED2010 от USGS стабильнее.)

Производит:
- data/processed/dem/elevation.tif — clip к BBOX, EPSG:4326, GeoTIFF.
- data/processed/dem/slope.tif — gdaldem slope, в градусах.

Использование:
    uv run python -m pipelines.download_dem
"""
from __future__ import annotations

import shutil
import subprocess
import zipfile
from pathlib import Path

import httpx
import rasterio
import rasterio.windows
import typer
from rasterio.windows import Window

from pipelines.bbox import BBOX

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "dem"
PROCESSED_DIR = ROOT / "data" / "processed" / "dem"

URL = (
    "https://edcintl.cr.usgs.gov/downloads/sciweb1/shared/topo/downloads/"
    "GMTED/Grid_ZipFiles/mn30_grd.zip"
)

app = typer.Typer(add_completion=False, help=__doc__)


def _download(url: str, dst: Path) -> None:
    if dst.exists() and dst.stat().st_size > 100_000_000:
        typer.echo(f"  • кэш: {dst.name} ({dst.stat().st_size / 1e6:.1f} МБ)")
        return
    typer.echo(f"  • качаю {url} → {dst}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with httpx.stream("GET", url, follow_redirects=True, timeout=600.0) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        done = 0
        with dst.open("wb") as f:
            for chunk in r.iter_bytes(chunk_size=1 << 20):
                f.write(chunk)
                done += len(chunk)
                if total:
                    pct = 100 * done / total
                    typer.echo(f"\r    {pct:5.1f}% ({done / 1e6:.0f} МБ)", nl=False)
        typer.echo("")


def _clip_to_bbox(src_path: Path, dst_path: Path) -> None:
    """Обрезаем глобальный raster до BBOX через rasterio Window."""
    typer.echo(f"  • clip → {dst_path.name}")
    with rasterio.open(src_path) as src:
        win = rasterio.windows.from_bounds(
            BBOX.west, BBOX.south, BBOX.east, BBOX.north,
            transform=src.transform,
        )
        # clamp
        win = win.intersection(Window(0, 0, src.width, src.height))
        win = win.round_offsets(op="floor").round_lengths(op="ceil")
        data = src.read(1, window=win)
        new_transform = src.window_transform(win)
        profile = src.profile.copy()
        profile.update(
            height=int(win.height),
            width=int(win.width),
            transform=new_transform,
            compress="DEFLATE",
            tiled=True,
        )
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        with rasterio.open(dst_path, "w", **profile) as dst:
            dst.write(data, 1)


def _compute_slope(elev_path: Path, slope_path: Path) -> None:
    """gdaldem slope — в градусах, по наклону рельефа."""
    if shutil.which("gdaldem") is None:
        typer.echo("  ⚠ gdaldem не найден — пропуск slope")
        return
    typer.echo(f"  • slope → {slope_path.name}")
    if slope_path.exists():
        slope_path.unlink()
    subprocess.run([
        "gdaldem", "slope",
        str(elev_path), str(slope_path),
        "-compute_edges",
        "-of", "GTiff",
        "-co", "COMPRESS=DEFLATE",
        "-co", "TILED=YES",
    ], check=True)


def _unzip_grid(zip_path: Path, dst_dir: Path) -> Path:
    """Распаковываем mn30_grd.zip и возвращаем путь к ESRI Grid папке."""
    dst_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(dst_dir)
    # ESRI Grid — папка с *.adf внутри. rasterio читает по пути к папке
    # или к файлу w001001.adf.
    for adf in dst_dir.rglob("w001001.adf"):
        return adf.parent
    raise RuntimeError(f"ESRI Grid не найден в {dst_dir}")


@app.command()
def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    raw_zip = RAW_DIR / "mn30_grd.zip"
    _download(URL, raw_zip)
    grid_dir = _unzip_grid(raw_zip, RAW_DIR / "mn30_grd")
    elev = PROCESSED_DIR / "elevation.tif"
    slope = PROCESSED_DIR / "slope.tif"
    _clip_to_bbox(grid_dir, elev)
    _compute_slope(elev, slope)
    typer.echo(f"  ✓ {elev.relative_to(ROOT)}  ({elev.stat().st_size / 1e6:.1f} МБ)")
    if slope.exists():
        typer.echo(f"  ✓ {slope.relative_to(ROOT)}  ({slope.stat().st_size / 1e6:.1f} МБ)")


if __name__ == "__main__":
    app()
