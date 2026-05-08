"""Beyer 2020 палеобиомы → PMTiles.

Берёт single-band uint8 GeoTIFF (классы BIOME4, 0..28) из
data/processed/biomes_beyer/<year_ce>.tif, раскрашивает по палитре
BIOME4, репроецирует в EPSG:3857, режет в MBTiles → конвертирует в
PMTiles `biomes_beyer_<year_ce>.pmtiles`.

Использование:
    uv run python -m pipelines.build_biomes_beyer_pmtiles
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np
import rasterio
import rioxarray  # noqa: F401
import typer
from rasterio.enums import Resampling
from rasterio.warp import calculate_default_transform, reproject

ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = ROOT / "data" / "processed" / "biomes_beyer"
OUT_DIR = ROOT / "data" / "processed" / "biomes_beyer_rgb"
PMTILES_DIR = ROOT / "data" / "pmtiles"

# BIOME4 палитра (Kaplan 2003; цвета адаптированы для тёмной темы карты).
# 0 = вода / ноль-данные, 1..28 — наземные биомы по нумерации BIOME4.
BIOME4_LABELS = {
    0:  ("Water / no data",                "#88a4b8"),
    1:  ("Tropical evergreen forest",      "#0a6b1a"),
    2:  ("Tropical semi-deciduous forest", "#1f8c2d"),
    3:  ("Tropical deciduous forest",      "#3aa84a"),
    4:  ("Temperate deciduous forest",     "#5db95e"),
    5:  ("Temperate conifer forest",       "#3a7a4a"),
    6:  ("Warm mixed forest",              "#7ec077"),
    7:  ("Cool mixed forest",              "#5e8e6a"),
    8:  ("Cool conifer forest",            "#487058"),
    9:  ("Cold mixed forest",              "#5b8786"),
    10: ("Evergreen taiga",                "#1f5e58"),
    11: ("Deciduous taiga",                "#3b7e6f"),
    12: ("Tropical savanna",               "#cdb04a"),
    13: ("Tropical xerophytic shrub",      "#bf8a3a"),
    14: ("Temperate xerophytic shrub",     "#a98050"),
    15: ("Temperate sclerophyll wood",     "#bf9b5e"),
    16: ("Temperate broadleaved savanna",  "#c9a957"),
    17: ("Open conifer woodland",          "#7e8d70"),
    18: ("Boreal parkland",                "#9aa580"),
    19: ("Tropical grassland",             "#dcc15e"),
    20: ("Temperate grassland",            "#d4b450"),
    21: ("Desert",                         "#e8d28a"),
    22: ("Steppe tundra",                  "#a8b5b0"),
    23: ("Shrub tundra",                   "#90a8a0"),
    24: ("Dwarf shrub tundra",             "#b8c4be"),
    25: ("Prostrate shrub tundra",         "#c4ccc8"),
    26: ("Cushion forb / lichen / moss",   "#d6dcd8"),
    27: ("Barren",                         "#a8a8a0"),
    28: ("Land ice",                       "#f0f0f0"),
}

app = typer.Typer(add_completion=False, help=__doc__)


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _to_rgb(class_arr: np.ndarray) -> np.ndarray:
    """uint8 (H,W) с кодами 0..28 → RGBA uint8 (H,W,4)."""
    h, w = class_arr.shape
    rgba = np.zeros((h, w, 4), dtype="uint8")
    for code, (_, hex_color) in BIOME4_LABELS.items():
        mask = class_arr == code
        if not mask.any():
            continue
        r, g, b = _hex_to_rgb(hex_color)
        # Полупрозрачно — чтобы под биомом был виден рельеф/контур.
        alpha = 0 if code == 0 else 200
        rgba[mask] = [r, g, b, alpha]
    return rgba


def _save_rgba(rgba: np.ndarray, ref: rasterio.io.DatasetReader, dst: Path) -> None:
    profile = ref.profile.copy()
    profile.update(count=4, dtype="uint8", photometric="RGB", compress="DEFLATE", nodata=None)
    dst.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(dst, "w", **profile) as out:
        for i in range(4):
            out.write(rgba[:, :, i], i + 1)


def _to_web_mercator(src: Path, dst: Path) -> None:
    """Explicit dst_transform по полным границам Web Mercator —
    избегает 4-км gap у антимеридиана, который даёт calculate_default_transform.
    """
    from rasterio.transform import from_bounds
    WM_X = 20037508.342789244
    WM_Y = 20037508.342789244  # ±85.0511°
    with rasterio.open(src) as s:
        # Сохраняем относительный аспект исходного растра.
        in_w, in_h = s.width, s.height
        # Целевой растр: ширина max(in_w * 2, 2048), высота пропорционально.
        width = max(in_w, 1024) * 2
        height = int(round(width * (WM_Y / WM_X)))
        transform = from_bounds(-WM_X, -WM_Y, WM_X, WM_Y, width, height)
        kwargs = s.meta.copy()
        kwargs.update(crs="EPSG:3857", transform=transform, width=width, height=height)
        with rasterio.open(dst, "w", **kwargs) as d:
            for i in range(1, s.count + 1):
                reproject(
                    source=rasterio.band(s, i),
                    destination=rasterio.band(d, i),
                    src_transform=s.transform, src_crs=s.crs,
                    dst_transform=transform, dst_crs="EPSG:3857",
                    resampling=Resampling.nearest,
                )


def _build_pmtiles(rgb_3857: Path, mbtiles: Path, pmtiles: Path, layer_name: str) -> None:
    if mbtiles.exists():
        mbtiles.unlink()
    subprocess.run(
        ["rio", "mbtiles", str(rgb_3857), str(mbtiles),
         "--zoom-levels", "1..6", "--format", "PNG", "--title", layer_name],
        check=True,
    )
    if shutil.which("pmtiles"):
        if pmtiles.exists():
            pmtiles.unlink()
        subprocess.run(["pmtiles", "convert", str(mbtiles), str(pmtiles)], check=True)


@app.command()
def main() -> None:
    if not SRC_DIR.exists():
        raise typer.BadParameter(
            f"Нет {SRC_DIR.relative_to(ROOT)} — сначала: uv run python -m pipelines.download_biomes_beyer"
        )
    PMTILES_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sources = sorted(SRC_DIR.glob("*.tif"), key=lambda p: int(p.stem))
    typer.echo(f"==> Beyer 2020 палеобиомы: {len(sources)} стопов")
    for src in sources:
        year_ce = src.stem
        rgb_4326 = OUT_DIR / f"{year_ce}_rgba.tif"
        rgb_3857 = OUT_DIR / f"{year_ce}_rgba_3857.tif"
        mbtiles  = PMTILES_DIR / f"biomes_beyer_{year_ce}.mbtiles"
        pmtiles  = PMTILES_DIR / f"biomes_beyer_{year_ce}.pmtiles"
        if pmtiles.exists():
            typer.echo(f"  • {year_ce}: уже есть, пропуск")
            continue
        typer.echo(f"  • {year_ce}: класс → RGBA → 3857 → PMTiles")
        with rasterio.open(src) as s:
            arr = s.read(1)
            rgba = _to_rgb(arr)
            _save_rgba(rgba, s, rgb_4326)
        _to_web_mercator(rgb_4326, rgb_3857)
        _build_pmtiles(rgb_3857, mbtiles, pmtiles, f"biomes_beyer_{year_ce}")
    typer.echo(f"  ✓ {len(sources)} PMTiles в {PMTILES_DIR.relative_to(ROOT)}/biomes_beyer_*.pmtiles")


if __name__ == "__main__":
    app()
