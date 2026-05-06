"""HYDE 3.3 → RGB PMTiles. По одному PMTiles на (variable × year).

Источник: data/processed/hyde/{var}_{label}.tif (после download_hyde.py).

Палитры:
- popd     — viridis, log10-scale [0.1 .. 1000] чел./км²
- cropland — YlGn, linear [0..1] fraction
- grazing  — OrRd, linear [0..1] fraction

Использование:
    uv run python -m pipelines.build_hyde_pmtiles
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import matplotlib
import numpy as np
import rasterio
import typer
import xarray as xr
from rasterio.enums import Resampling
from rasterio.warp import calculate_default_transform, reproject

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "data" / "processed" / "hyde"
RGB_DIR = ROOT / "data" / "processed" / "hyde_rgb"
PMTILES_DIR = ROOT / "data" / "pmtiles"

# Параметры по переменным.
# log: применять log10(x+1) перед нормализацией [vmin, vmax]
VAR_PARAMS = {
    "popd":     {"cmap": "viridis", "vmin": 0.0, "vmax": 3.0,  "log": True,
                 "label": "плотность населения, чел./км²"},
    "cropland": {"cmap": "YlGn",    "vmin": 0.0, "vmax": 1.0,  "log": False,
                 "label": "доля пахоты"},
    "grazing":  {"cmap": "OrRd",    "vmin": 0.0, "vmax": 1.0,  "log": False,
                 "label": "доля пастбищ"},
}

app = typer.Typer(add_completion=False, help=__doc__)


def _normalize_to_rgb(src: Path, dst: Path, cfg: dict) -> None:
    da = xr.open_dataarray(src, engine="rasterio").squeeze()
    arr = da.values.astype("float32")
    nodata = da.rio.nodata
    mask = np.isnan(arr)
    if nodata is not None:
        mask |= arr == nodata
    if cfg["log"]:
        arr_t = np.log10(np.maximum(arr, 0.0) + 1.0)
    else:
        arr_t = arr
    norm = np.clip((arr_t - cfg["vmin"]) / (cfg["vmax"] - cfg["vmin"]), 0.0, 1.0)
    cmap = matplotlib.colormaps[cfg["cmap"]]
    rgba = (cmap(norm) * 255).astype("uint8")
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


def _build_pmtiles(rgb_3857: Path, mbtiles: Path, pmtiles: Path, name: str) -> None:
    if mbtiles.exists():
        mbtiles.unlink()
    subprocess.run([
        "rio", "mbtiles", str(rgb_3857), str(mbtiles),
        "--zoom-levels", "1..7",
        "--format", "PNG",
        "--title", name,
    ], check=True)
    if shutil.which("pmtiles") is None:
        return
    if pmtiles.exists():
        pmtiles.unlink()
    subprocess.run(["pmtiles", "convert", str(mbtiles), str(pmtiles)], check=True)


@app.command()
def main() -> None:
    if not SRC_DIR.exists():
        raise typer.BadParameter("Сначала запусти download_hyde.py")
    RGB_DIR.mkdir(parents=True, exist_ok=True)
    PMTILES_DIR.mkdir(parents=True, exist_ok=True)

    src_tifs = sorted(SRC_DIR.glob("*.tif"))
    typer.echo(f"  ⇒ {len(src_tifs)} HYDE TIFFs")

    for src in src_tifs:
        # Имя: popd_2000AD.tif → var=popd, label=2000AD
        stem = src.stem
        var = stem.split("_")[0]
        if var not in VAR_PARAMS:
            typer.echo(f"  ⚠ skip {stem}: unknown var")
            continue
        cfg = VAR_PARAMS[var]
        label = stem[len(var) + 1:]
        out_name = f"hyde_{var}_{label}"
        rgb = RGB_DIR / f"{out_name}_rgb.tif"
        rgb_3857 = RGB_DIR / f"{out_name}_rgb_3857.tif"
        mbtiles = PMTILES_DIR / f"{out_name}.mbtiles"
        pmtiles = PMTILES_DIR / f"{out_name}.pmtiles"

        if pmtiles.exists() and pmtiles.stat().st_mtime >= src.stat().st_mtime:
            typer.echo(f"  • {out_name}: пропуск (актуальные)")
            continue
        typer.echo(f"==> {out_name} ({cfg['label']})")
        if not rgb.exists():
            _normalize_to_rgb(src, rgb, cfg)
        if not rgb_3857.exists():
            _to_web_mercator(rgb, rgb_3857)
        _build_pmtiles(rgb_3857, mbtiles, pmtiles, out_name)
        typer.echo(f"  ✓ {pmtiles.name}")


if __name__ == "__main__":
    app()
