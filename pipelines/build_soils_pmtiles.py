"""Соберём PMTiles для категориального растра почв (WRB).

Источник: data/processed/soils/soiltype.tif (после download_soils.py).
32 категории WRB Reference Soil Group → 32 фиксированных цвета +
прозрачность для nodata (255).

Использует тот же путь rendering: RGB GeoTIFF → 3857 → mbtiles → pmtiles.

Использование:
    uv run python -m pipelines.build_soils_pmtiles
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np
import rasterio
import typer
from rasterio.enums import Resampling
from rasterio.warp import calculate_default_transform, reproject

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "processed" / "soils" / "soiltype.tif"
RGB_DIR = ROOT / "data" / "processed" / "soils_rgb"
PMTILES_DIR = ROOT / "data" / "pmtiles"

# 32 цвета — категориальная палитра. Подобрана так, чтобы основные группы
# почв читались на карте: чернозёмы — чёрный/коричневый, песчаные —
# жёлтый, торфяные — тёмно-красный и т. д.
SOIL_COLORS_HEX = {
    1:  "#a04040",  # Acrisols — кислые тропические
    2:  "#8b7d6e",  # Albeluvisols
    3:  "#a55a3a",  # Alisols
    4:  "#3a4f3a",  # Andosols — вулканические
    5:  "#f0d878",  # Arenosols — песчаные
    6:  "#dec890",  # Calcisols
    7:  "#9b8458",  # Cambisols
    8:  "#1a1a1a",  # Chernozems — чернозёмы
    9:  "#a8c0d8",  # Cryosols — мерзлота
    10: "#bea060",  # Durisols
    11: "#cc4848",  # Ferralsols — тропические красные
    12: "#5c8aaf",  # Fluvisols — аллювий
    13: "#506a72",  # Gleysols — глеевые
    14: "#e0d4a8",  # Gypsisols
    15: "#5a2e2e",  # Histosols — торфяники
    16: "#a85a40",  # Kastanozems — каштаноземы
    17: "#888888",  # Leptosols — маломощные
    18: "#c08858",  # Lixisols
    19: "#9c6840",  # Luvisols — бурые лесные
    20: "#a83a3a",  # Nitisols
    21: "#6e5e3e",  # Phaeozems — серые лесные
    22: "#88a08c",  # Planosols
    23: "#bf6e4e",  # Plinthosols
    24: "#3e3a5e",  # Podzols — подзолы
    25: "#a89878",  # Regosols
    26: "#fff5b8",  # Solonchaks — солончаки
    27: "#e8e0a8",  # Solonetz
    28: "#5a7080",  # Stagnosols
    29: "#2c2c2c",  # Technosols
    30: "#3a5e3a",  # Umbrisols
    31: "#332220",  # Vertisols
    32: "#888888",  # Urban
}
NODATA = 255

app = typer.Typer(add_completion=False, help=__doc__)


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _to_rgba(class_arr: np.ndarray) -> np.ndarray:
    """class_arr: H×W uint8 с категориями WRB. Возвращает H×W×4 RGBA."""
    h, w = class_arr.shape
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    for code, hex_color in SOIL_COLORS_HEX.items():
        mask = class_arr == code
        if not mask.any():
            continue
        r, g, b = _hex_to_rgb(hex_color)
        rgba[mask] = [r, g, b, 230]
    return rgba


def _save_rgba_geotiff(rgba: np.ndarray, ref_path: Path, dst: Path) -> None:
    with rasterio.open(ref_path) as ref:
        profile = ref.profile.copy()
        profile.update(
            driver="GTiff",
            count=4,
            dtype="uint8",
            photometric="RGB",
            compress="DEFLATE",
            tiled=True,
            nodata=None,
        )
        h, w = rgba.shape[:2]
        profile["height"] = h
        profile["width"] = w
        with rasterio.open(dst, "w", **profile) as o:
            for b in range(4):
                o.write(rgba[:, :, b], b + 1)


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
                    resampling=Resampling.nearest if i == 4 else Resampling.nearest,
                )


def _build_pmtiles(rgb_3857: Path, mbtiles: Path, pmtiles: Path) -> None:
    if mbtiles.exists():
        mbtiles.unlink()
    subprocess.run([
        "rio", "mbtiles", str(rgb_3857), str(mbtiles),
        "--zoom-levels", "1..7",
        "--format", "PNG",
        "--title", "soiltype",
    ], check=True)
    if shutil.which("pmtiles") is None:
        typer.echo("  ⚠ pmtiles CLI не найден")
        return
    if pmtiles.exists():
        pmtiles.unlink()
    subprocess.run(["pmtiles", "convert", str(mbtiles), str(pmtiles)], check=True)


@app.command()
def main(
    downsample: int = typer.Option(
        20,
        help="Шаг decimation: для zoom 1-7 хватает ~5 км/пиксель (250m × 20).",
    ),
) -> None:
    if not SRC.exists():
        raise typer.BadParameter("Сначала запусти download_soils.py")
    RGB_DIR.mkdir(parents=True, exist_ok=True)
    PMTILES_DIR.mkdir(parents=True, exist_ok=True)

    typer.echo("==> soiltype")
    rgb = RGB_DIR / "soiltype_rgba.tif"
    rgb_3857 = RGB_DIR / "soiltype_rgba_3857.tif"
    mbtiles = PMTILES_DIR / "soiltype.mbtiles"
    pmtiles = PMTILES_DIR / "soiltype.pmtiles"

    typer.echo(f"  • read+downsample (×{downsample})")
    with rasterio.open(SRC) as src:
        # 11.6G pixels at 250m → 29M pixels at 5km (×20). Категориальный
        # nearest-neighbor выбирает максимально частую категорию в окне.
        new_h = src.height // downsample
        new_w = src.width // downsample
        arr = src.read(
            1,
            out_shape=(new_h, new_w),
            resampling=Resampling.mode,  # моду — наиболее частая категория
        )
        # Обновлённый transform для downsampled grid
        new_transform = src.transform * src.transform.scale(
            src.width / new_w, src.height / new_h
        )
    typer.echo(f"  • {arr.shape} → RGBA")
    rgba = _to_rgba(arr)
    h, w = rgba.shape[:2]
    profile = {
        "driver": "GTiff",
        "height": h,
        "width": w,
        "count": 4,
        "dtype": "uint8",
        "crs": "EPSG:4326",
        "transform": new_transform,
        "compress": "DEFLATE",
        "tiled": True,
        "photometric": "RGB",
    }
    with rasterio.open(rgb, "w", **profile) as o:
        for b in range(4):
            o.write(rgba[:, :, b], b + 1)
    typer.echo("  • web-mercator")
    _to_web_mercator(rgb, rgb_3857)
    typer.echo("  • mbtiles → pmtiles")
    _build_pmtiles(rgb_3857, mbtiles, pmtiles)
    typer.echo(f"  ✓ {pmtiles.relative_to(ROOT)}  ({pmtiles.stat().st_size / 1e6:.1f} МБ)")


if __name__ == "__main__":
    app()
