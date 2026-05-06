"""HYDE 3.3 — историческая база населения / землепользования (Klein Goldewijk).

Источник: https://landuse.sites.uu.nl/hyde-project/
Данные через Yoda: https://geo.public.data.uu.nl/vault-hyde/HYDE%203.3%5B...%5D/
Лицензия: CC-BY-NC-SA 4.0.

Качаем ZIP-архивы за конкретные годы (ESRI ASCII grids, 5 arc-min),
распаковываем и конвертируем в GeoTIFF.

3 переменные * 5 дат = 15 raster слоёв:
- popd  (плотность населения, чел./км²)
- cropland (доля пахоты, 0..1)
- grazing (доля пастбищ, 0..1)

Даты: -2000, 0, 1000, 1500, 2000 AD (точки доступные в HYDE 3.3).

Использование:
    uv run python -m pipelines.download_hyde
"""
from __future__ import annotations

import zipfile
from pathlib import Path

import httpx
import numpy as np
import rasterio
import typer

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "hyde"
PROCESSED_DIR = ROOT / "data" / "processed" / "hyde"

BASE_URL = (
    "https://geo.public.data.uu.nl/vault-hyde/HYDE%203.3%5B1701183392%5D/"
    "original/hyde33_c7_base_mrt2023/zip"
)

# Годы и кодировка имени файла в HYDE
DATES = [
    (-10000, "10000BC"),
    (-3000,  "3000BC"),
    (-1000,  "1000BC"),
    (0,      "0AD"),
    (1000,   "1000AD"),
    (1500,   "1500AD"),
    (1700,   "1700AD"),
    (1900,   "1900AD"),
    (2000,   "2000AD"),
]

# Переменные: var_name → (zip_kind, ascii_pattern_template)
# Из HYDE 3.3:
#   *AD_pop.zip → popc, popd, urbc, rurc, uopp
#   *AD_lu.zip  → cropland, grazing, conv_rangeland, ir_rice, etc.
VARS = {
    "popd":     ("pop", "popd_{label}.asc"),       # density чел./км²
    "cropland": ("lu",  "cropland{label}.asc"),    # часто без _ перед year
    "grazing":  ("lu",  "grazing{label}.asc"),
}

app = typer.Typer(add_completion=False, help=__doc__)


def _download(url: str, dst: Path) -> None:
    if dst.exists() and dst.stat().st_size > 1_000_000:
        typer.echo(f"  • кэш: {dst.name}")
        return
    typer.echo(f"  • {dst.name}")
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
                    typer.echo(f"\r    {pct:5.1f}% ({done / 1e6:.0f} МБ)", nl=False)
        typer.echo("")


def _ascii_to_tif(asc: Path, tif: Path) -> None:
    """ESRI ASCII Grid → GeoTIFF. HYDE asc обычно EPSG:4326 5 arc-min."""
    typer.echo(f"  • {asc.name} → {tif.name}")
    with rasterio.open(asc) as src:
        data = src.read(1)
        profile = {
            "driver": "GTiff",
            "height": src.height,
            "width": src.width,
            "count": 1,
            "dtype": data.dtype,
            "crs": src.crs or "EPSG:4326",
            "transform": src.transform,
            "compress": "DEFLATE",
            "nodata": src.nodata,
        }
        with rasterio.open(tif, "w", **profile) as dst:
            dst.write(data, 1)


def _find_in_zip(zf: zipfile.ZipFile, var_template: str, label: str) -> str | None:
    """HYDE именования варьируются: cropland2000AD.asc, cropland_2000AD.asc.
    Пробуем оба варианта."""
    candidates = [
        var_template.format(label=label),
        var_template.format(label=f"_{label}"),
    ]
    names = zf.namelist()
    for cand in candidates:
        if cand in names:
            return cand
    # Substring match
    for n in names:
        if all(part in n for part in (label, var_template.split("{")[0])):
            return n
    return None


@app.command()
def main() -> None:
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    for year_signed, label in DATES:
        # Downloads
        zips = {}
        for kind in {"pop", "lu"}:
            url = f"{BASE_URL}/{label}_{kind}.zip"
            dst = RAW_DIR / f"{label}_{kind}.zip"
            try:
                _download(url, dst)
                zips[kind] = dst
            except Exception as e:
                typer.echo(f"  ⚠ {url}: {e}")

        # Extract & convert each variable
        for var_name, (zip_kind, pattern) in VARS.items():
            if zip_kind not in zips:
                continue
            zf = zipfile.ZipFile(zips[zip_kind])
            asc_name = _find_in_zip(zf, pattern, label)
            if not asc_name:
                typer.echo(f"  ⚠ {var_name} {label}: не найдено в {zips[zip_kind].name}")
                continue
            extract_dir = RAW_DIR / f"{label}_{zip_kind}_extracted"
            extract_dir.mkdir(parents=True, exist_ok=True)
            asc_path = extract_dir / asc_name
            if not asc_path.exists():
                zf.extract(asc_name, extract_dir)
            tif_path = PROCESSED_DIR / f"{var_name}_{label}.tif"
            if not tif_path.exists():
                _ascii_to_tif(asc_path, tif_path)
            zf.close()

    # Финал: список того, что получилось
    tifs = sorted(PROCESSED_DIR.glob("*.tif"))
    typer.echo(f"  ✓ {len(tifs)} GeoTIFF в {PROCESSED_DIR.relative_to(ROOT)}")


if __name__ == "__main__":
    app()
