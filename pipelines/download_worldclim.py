"""Скачивание WorldClim 2.1 (30 arc-sec) для базового климата.

Стратегия:
1. Скачать три zip-архива: tavg, prec, bio (~общий размер ~6 ГБ).
2. Распаковать GeoTIFF в data/raw/worldclim/.
3. Обрезать по BBOX и сохранить как COG в data/processed/worldclim/.
   Из bio оставляем только bio4 (T seasonality) и bio15 (precip seasonality).

WorldClim 2.1 30s base period: 1970–2000.

Использование:
    uv run python -m pipelines.download_worldclim
    uv run python -m pipelines.download_worldclim --skip-download   # только обработка
"""
from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

import httpx
import rioxarray  # noqa: F401  (нужен для аксессора .rio)
import typer
import xarray as xr
from tenacity import retry, stop_after_attempt, wait_exponential

from pipelines.bbox import BBOX

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "worldclim"
PROCESSED_DIR = ROOT / "data" / "processed" / "worldclim"

WORLDCLIM_BASE = "https://geodata.ucdavis.edu/climate/worldclim/2_1/base"
ARCHIVES = {
    "tavg": f"{WORLDCLIM_BASE}/wc2.1_30s_tavg.zip",
    "prec": f"{WORLDCLIM_BASE}/wc2.1_30s_prec.zip",
    "bio":  f"{WORLDCLIM_BASE}/wc2.1_30s_bio.zip",
}

KEEP_BIO = {"bio_4", "bio_15"}  # сезонность T и осадков

app = typer.Typer(add_completion=False, help=__doc__)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=4, max=60))
def _download(url: str, dest: Path) -> None:
    """HTTP-загрузка с резюмированием по размеру (skip if exists и >0)."""
    if dest.exists() and dest.stat().st_size > 0:
        typer.echo(f"  • уже есть: {dest.name} ({dest.stat().st_size / 1e6:.1f} МБ)")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    typer.echo(f"  ↓ {url}")
    with httpx.stream("GET", url, follow_redirects=True, timeout=None) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        downloaded = 0
        last_pct = -1
        with dest.open("wb") as f:
            for chunk in r.iter_bytes(chunk_size=1 << 20):
                f.write(chunk)
                downloaded += len(chunk)
                if total:
                    pct = int(downloaded * 100 / total)
                    if pct != last_pct and pct % 5 == 0:
                        typer.echo(f"    {pct}%  {downloaded / 1e6:.0f}/{total / 1e6:.0f} МБ")
                        last_pct = pct
    typer.echo(f"  ✓ {dest.name}")


def _unzip(zip_path: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(target)


def _crop_to_cog(src: Path, dst: Path) -> None:
    if dst.exists() and dst.stat().st_size > 0:
        return
    dst.parent.mkdir(parents=True, exist_ok=True)
    da = xr.open_dataarray(src, engine="rasterio")
    cropped = da.rio.clip_box(*BBOX.as_tuple())
    cropped.rio.to_raster(
        dst,
        driver="COG",
        compress="DEFLATE",
        predictor=2,
        BIGTIFF="IF_SAFER",
    )


@app.command()
def main(
    skip_download: bool = typer.Option(False, help="Не скачивать, только обрабатывать."),
    cleanup_raw: bool = typer.Option(
        False, "--cleanup-raw",
        help="Удалить распакованные tif и архивы после конверсии в COG (экономит ~20 ГБ).",
    ),
) -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    if not skip_download:
        typer.echo("==> Скачивание WorldClim 2.1 (30s)")
        for var, url in ARCHIVES.items():
            zip_path = RAW_DIR / f"wc2.1_30s_{var}.zip"
            _download(url, zip_path)

    # Распаковка + обработка каждой переменной по очереди, чтобы пиковое
    # требование к диску было минимальным: после успешной обработки переменной
    # удаляем и .zip, и распакованную директорию.
    typer.echo("==> Распаковка и обрезка")
    for var in ARCHIVES:
        zip_path = RAW_DIR / f"wc2.1_30s_{var}.zip"
        unzip_dir = RAW_DIR / var

        # 1. Распаковываем если папки нет и есть .zip
        if zip_path.exists() and (not unzip_dir.exists() or not any(unzip_dir.iterdir())):
            typer.echo(f"  ⤷ {zip_path.name} → {unzip_dir.name}/")
            _unzip(zip_path, unzip_dir)

        if not unzip_dir.exists():
            continue

        # 2. Конвертируем нужные tif в COG
        if var in ("tavg", "prec"):
            for src in sorted(unzip_dir.glob(f"wc2.1_30s_{var}_*.tif")):
                month = src.stem.rsplit("_", 1)[-1]
                dst = PROCESSED_DIR / f"{var}_{month}.tif"
                typer.echo(f"  • {src.name} → {dst.name}")
                _crop_to_cog(src, dst)
        elif var == "bio":
            for src in sorted(unzip_dir.glob("wc2.1_30s_bio_*.tif")):
                idx = src.stem.rsplit("_", 1)[-1]
                if f"bio_{idx}" not in KEEP_BIO:
                    continue
                dst = PROCESSED_DIR / f"bio_{idx}.tif"
                typer.echo(f"  • {src.name} → {dst.name}")
                _crop_to_cog(src, dst)

        # 3. Опциональная очистка raw после успешной обработки.
        if cleanup_raw:
            try:
                shutil.rmtree(unzip_dir)
                typer.echo(f"  ✗ удалил {unzip_dir.name}/")
            except OSError:
                pass
            try:
                zip_path.unlink()
                typer.echo(f"  ✗ удалил {zip_path.name}")
            except OSError:
                pass

    typer.echo("==> Готово.")
    total_mb = sum(p.stat().st_size for p in PROCESSED_DIR.glob("*.tif")) / 1e6
    typer.echo(f"   processed/: {total_mb:.1f} МБ")


if __name__ == "__main__":
    app()


def _cleanup_test_only() -> None:
    """Утилита разработки — НЕ для прод-использования."""
    shutil.rmtree(PROCESSED_DIR, ignore_errors=True)
