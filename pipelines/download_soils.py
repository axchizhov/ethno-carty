"""ISRIC SoilGrids 2017 — категориальный «тип почвы» по WRB.

Источник: ISRIC SoilGrids former 2017,
https://files.isric.org/soilgrids/former/2017-03-10/data/TAXNWRB_250m_ll.tif
~602 MB single GeoTIFF, 250m resolution, EPSG:4326. CC-BY 4.0.

Производит:
- data/processed/soils/soiltype.tif — clip к BBOX, GeoTIFF Byte с
  категориями 1..32 (WRB Reference Soil Group).

Использование:
    uv run python -m pipelines.download_soils
"""
from __future__ import annotations

import zipfile  # noqa: F401  (для расширения)
from pathlib import Path

import httpx
import rasterio
import rasterio.windows
import typer
from rasterio.windows import Window

from pipelines.bbox import BBOX

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "soils"
PROCESSED_DIR = ROOT / "data" / "processed" / "soils"

URL = "https://files.isric.org/soilgrids/former/2017-03-10/data/TAXNWRB_250m_ll.tif"

# WRB Reference Soil Groups — соответствие коду в TAXNWRB.
# Полный список по документации ISRIC SoilGrids 2017.
WRB_RU = {
    1: "Acrisols (акрисоли)",
    2: "Albeluvisols (альбелювисоли)",
    3: "Alisols (алисоли)",
    4: "Andosols (андосоли)",
    5: "Arenosols (арeносоли)",
    6: "Calcisols (калькисоли)",
    7: "Cambisols (камбисоли)",
    8: "Chernozems (чернозёмы)",
    9: "Cryosols (криосоли / мерзлотные)",
    10: "Durisols (дурисоли)",
    11: "Ferralsols (ферральсоли)",
    12: "Fluvisols (флювисоли / аллювий)",
    13: "Gleysols (глеесоли)",
    14: "Gypsisols (гипсисоли)",
    15: "Histosols (гистосоли / торфы)",
    16: "Kastanozems (каштаноземы)",
    17: "Leptosols (лептосоли / маломощные)",
    18: "Lixisols (ликсисоли)",
    19: "Luvisols (лювисоли / бурые лесные)",
    20: "Nitisols (нитисоли)",
    21: "Phaeozems (фаеоземы / серые лесные)",
    22: "Planosols (планосоли)",
    23: "Plinthosols (плинтосоли)",
    24: "Podzols (подзолы)",
    25: "Regosols (регосоли)",
    26: "Solonchaks (солончаки)",
    27: "Solonetz (солонцы)",
    28: "Stagnosols (стагносоли)",
    29: "Technosols (техносоли)",
    30: "Umbrisols (умбрисоли)",
    31: "Vertisols (вертисоли)",
    32: "Urban / built-up",
}

app = typer.Typer(add_completion=False, help=__doc__)


def _download(url: str, dst: Path) -> None:
    if dst.exists() and dst.stat().st_size > 100_000_000:
        typer.echo(f"  • кэш: {dst.name} ({dst.stat().st_size / 1e6:.1f} МБ)")
        return
    typer.echo(f"  • качаю {url} → {dst}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with httpx.stream("GET", url, follow_redirects=True, timeout=900.0) as r:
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
    typer.echo(f"  • clip → {dst_path.name}")
    with rasterio.open(src_path) as src:
        win = rasterio.windows.from_bounds(
            BBOX.west, BBOX.south, BBOX.east, BBOX.north,
            transform=src.transform,
        )
        win = win.intersection(Window(0, 0, src.width, src.height))
        win = win.round_offsets(op="floor").round_lengths(op="ceil")
        data = src.read(1, window=win)
        new_transform = src.window_transform(win)
        profile = {
            "driver": "GTiff",
            "height": int(win.height),
            "width": int(win.width),
            "count": 1,
            "dtype": data.dtype,
            "crs": src.crs,
            "transform": new_transform,
            "compress": "DEFLATE",
            "tiled": True,
            "nodata": src.nodata,
        }
        dst_path.parent.mkdir(parents=True, exist_ok=True)
        with rasterio.open(dst_path, "w", **profile) as dst:
            dst.write(data, 1)


@app.command()
def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    raw = RAW_DIR / "TAXNWRB_250m_ll.tif"
    _download(URL, raw)
    out = PROCESSED_DIR / "soiltype.tif"
    _clip_to_bbox(raw, out)
    typer.echo(f"  ✓ {out.relative_to(ROOT)}  ({out.stat().st_size / 1e6:.1f} МБ)")
    typer.echo(f"  • {len(WRB_RU)} категорий WRB")


if __name__ == "__main__":
    app()
