"""CHELSA-TraCE21k v1.0 — палеоклимат за 21000 лет с шагом 100 лет.

Источник: Karger et al. 2023, бакет switch.ch:
  https://os.zhdk.cloud.switch.ch/chelsav1/chelsa_trace/
  CC0, ~245 МБ на файл (30 arc-sec global).

Использует rasterio /vsicurl/ для частичного чтения BBOX без полной
закачки 245 МБ исходника.

Для каждой эпохи в catalog/chronologies.yaml (universal) скачиваем срезы
по полю climate_slice_bp (BP/100 → CHELSA timestep):
  bio01 (среднегодовая T °C × 10), bio04 (сезонность T),
  bio12 (годовые осадки мм), bio15 (сезонность осадков),
  12 месяцев tas (× 10) и pr (мм).

Артефакты: data/processed/chelsa_trace21k/<era>/<var>.tif

Использование:
    uv run python -m pipelines.download_chelsa_trace21k
    uv run python -m pipelines.download_chelsa_trace21k --era era_b   # одна эпоха
    uv run python -m pipelines.download_chelsa_trace21k --bio-only    # только bio (52 файла)
"""
from __future__ import annotations

from pathlib import Path

import httpx
import rasterio
import rasterio.windows
import typer
import yaml
from rasterio.windows import Window

from pipelines.bbox import BBOX

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "chelsa_trace"
PROCESSED_DIR = ROOT / "data" / "processed" / "chelsa_trace21k"
CHRONOLOGIES_YAML = ROOT / "catalog" / "chronologies.yaml"

BUCKET = "https://os.zhdk.cloud.switch.ch/chelsav1/chelsa_trace"

# CHELSA-TraCE21k именования
# bio: chelsa_trace/bio/CHELSA_TraCE21k_bio<NN>_<slice>_V1.0.tif
# tas: chelsa_trace/<tasmax|tasmin>/CHELSA_TraCE21k_<var>_<month>_<slice>_V1.0.tif
# pr:  chelsa_trace/pr/CHELSA_TraCE21k_pr_<month>_<slice>_V1.0.tif
# Для tas (mean) есть только tasmax+tasmin → считаем (max+min)/2 локально.
BIO_VARS = ["bio01", "bio04", "bio12", "bio15"]
MONTHS = list(range(1, 13))

app = typer.Typer(add_completion=False, help=__doc__)


def _bp_to_slice(bp: int | None) -> int | None:
    """climate_slice_bp (BP year, present=1950) → CHELSA timestep (BP/100, sign?).
    CHELSA TraCE21k slices: -200 (LGM, 20000 BP) … 19 (~1990 CE).
    Округляем до ближайшего шага 100 лет.
    """
    if bp is None:
        return None
    slice_ = -round(bp / 100.0)
    # CHELSA-TraCE21k диапазон -200 .. 19. Зажимаем.
    return max(-200, min(19, slice_))


DOWNSAMPLE = 10  # 30 arc-sec × 10 → 5 arc-min, ~10 км на пиксель.
# Для zoom 1-7 PMTiles этого достаточно; уменьшает файлы в ~100 раз
# (с ~470 МБ до ~5 МБ кропированных).


def _download_file(url: str, dst: Path) -> bool:
    """Качает большой файл через httpx с прогрессом."""
    if dst.exists() and dst.stat().st_size > 100_000_000:
        return True
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        with httpx.stream("GET", url, follow_redirects=True, timeout=900.0) as r:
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
        return True
    except Exception as e:
        typer.echo(f"\n  ⚠ {url}: {e}")
        if dst.exists():
            dst.unlink()
        return False


def _crop_local(src_path: Path, dst: Path) -> bool:
    """Читает скачанный TIFF, кропит в BBOX с downsample×10, пишет локально."""
    if dst.exists():
        return True
    try:
        from rasterio.enums import Resampling
        with rasterio.open(src_path) as src:
            win = rasterio.windows.from_bounds(
                BBOX.west, BBOX.south, BBOX.east, BBOX.north,
                transform=src.transform,
            )
            win = win.intersection(Window(0, 0, src.width, src.height))
            win = win.round_offsets(op="floor").round_lengths(op="ceil")
            new_h = max(int(win.height) // DOWNSAMPLE, 1)
            new_w = max(int(win.width)  // DOWNSAMPLE, 1)
            data = src.read(
                1, window=win, out_shape=(new_h, new_w),
                resampling=Resampling.average,
            )
            ow = int(win.width); oh = int(win.height)
            base_t = src.window_transform(win)
            new_transform = base_t * base_t.scale(ow / new_w, oh / new_h)
            profile = {
                "driver": "GTiff",
                "height": new_h, "width": new_w,
                "count": 1, "dtype": data.dtype,
                "crs": src.crs, "transform": new_transform,
                "compress": "DEFLATE", "tiled": True,
                "nodata": src.nodata,
            }
            dst.parent.mkdir(parents=True, exist_ok=True)
            with rasterio.open(dst, "w", **profile) as out:
                out.write(data, 1)
        return True
    except Exception as e:
        typer.echo(f"  ⚠ crop {src_path}: {e}")
        if dst.exists():
            dst.unlink()
        return False


def _stream_one(key: str, dst: Path, raw_dir: Path) -> bool:
    """Качает remote → crop → удаляет raw. Возвращает True при успехе."""
    if dst.exists():
        return True
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw = raw_dir / Path(key).name
    url = f"{BUCKET}/{key}"
    typer.echo(f"  ↓ {Path(key).name}")
    if not _download_file(url, raw):
        return False
    ok = _crop_local(raw, dst)
    raw.unlink(missing_ok=True)
    return ok


def _process_era(era_id: str, slice_: int, bio_only: bool) -> int:
    """Качает все нужные файлы для одной эпохи (download → crop → delete raw)."""
    out_dir = PROCESSED_DIR / era_id
    out_dir.mkdir(parents=True, exist_ok=True)
    raw_dir = RAW_DIR / era_id
    typer.echo(f"==> {era_id}  (timestep {slice_})")

    n_ok = 0
    # bio variables — 4 файла
    for bio in BIO_VARS:
        key = f"bio/CHELSA_TraCE21k_{bio}_{slice_}_V1.0.tif"
        dst = out_dir / f"{bio}.tif"
        if _stream_one(key, dst, raw_dir):
            n_ok += 1

    if bio_only:
        # Удалим пустую raw_dir
        try:
            raw_dir.rmdir()
        except OSError:
            pass
        typer.echo(f"  • {era_id}: {n_ok}/{len(BIO_VARS)} bio")
        return n_ok

    # pr — 12 месяцев (доступно напрямую)
    for m in MONTHS:
        key_pr = f"pr/CHELSA_TraCE21k_pr_{m}_{slice_}_V1.0.tif"
        dst_pr = out_dir / f"pr_{m:02d}.tif"
        if _stream_one(key_pr, dst_pr, raw_dir):
            n_ok += 1

    # tas (mean) = (tasmax + tasmin) / 2: качаем оба, считаем локально, удаляем raw
    import numpy as np
    for m in MONTHS:
        dst_tas = out_dir / f"tas_{m:02d}.tif"
        if dst_tas.exists():
            n_ok += 1
            continue
        max_key = f"tasmax/CHELSA_TraCE21k_tasmax_{m}_{slice_}_V1.0.tif"
        min_key = f"tasmin/CHELSA_TraCE21k_tasmin_{m}_{slice_}_V1.0.tif"
        max_raw = raw_dir / Path(max_key).name
        min_raw = raw_dir / Path(min_key).name
        max_url = f"{BUCKET}/{max_key}"
        min_url = f"{BUCKET}/{min_key}"
        typer.echo(f"  ↓ tas_{m:02d}")
        if not _download_file(max_url, max_raw) or not _download_file(min_url, min_raw):
            max_raw.unlink(missing_ok=True)
            min_raw.unlink(missing_ok=True)
            continue
        try:
            with rasterio.open(max_raw) as src_max:
                win = rasterio.windows.from_bounds(
                    BBOX.west, BBOX.south, BBOX.east, BBOX.north,
                    transform=src_max.transform,
                )
                win = win.intersection(Window(0, 0, src_max.width, src_max.height))
                win = win.round_offsets(op="floor").round_lengths(op="ceil")
                new_h = max(int(win.height) // DOWNSAMPLE, 1)
                new_w = max(int(win.width)  // DOWNSAMPLE, 1)
                from rasterio.enums import Resampling
                data_max = src_max.read(
                    1, window=win, out_shape=(new_h, new_w),
                    resampling=Resampling.average,
                ).astype("float32")
                ref_crs = src_max.crs
                ref_nodata = src_max.nodata
                ow = int(win.width); oh = int(win.height)
                base_t = src_max.window_transform(win)
                new_transform = base_t * base_t.scale(ow / new_w, oh / new_h)
            with rasterio.open(min_raw) as src_min:
                win2 = rasterio.windows.from_bounds(
                    BBOX.west, BBOX.south, BBOX.east, BBOX.north,
                    transform=src_min.transform,
                )
                win2 = win2.intersection(Window(0, 0, src_min.width, src_min.height))
                win2 = win2.round_offsets(op="floor").round_lengths(op="ceil")
                data_min = src_min.read(
                    1, window=win2, out_shape=(new_h, new_w),
                    resampling=Resampling.average,
                ).astype("float32")
            tas_mean = (data_max + data_min) / 2.0
            profile = {
                "driver": "GTiff",
                "height": new_h,
                "width": new_w,
                "count": 1,
                "dtype": "float32",
                "crs": ref_crs,
                "transform": new_transform,
                "compress": "DEFLATE",
                "tiled": True,
                "nodata": ref_nodata,
            }
            with rasterio.open(dst_tas, "w", **profile) as out:
                out.write(tas_mean, 1)
            n_ok += 1
        except Exception as e:
            typer.echo(f"  ⚠ tas_{m:02d}: {e}")
        finally:
            max_raw.unlink(missing_ok=True)
            min_raw.unlink(missing_ok=True)

    try:
        raw_dir.rmdir()
    except OSError:
        pass
    typer.echo(f"  • {era_id}: {n_ok} файлов")
    return n_ok


@app.command()
def main(
    era: str = typer.Option("", help="Один era_id из universal-хронологии (default: все)"),
    bio_only: bool = typer.Option(False, help="Только bio01/bio04/bio12/bio15 (быстрее)"),
) -> None:
    if not CHRONOLOGIES_YAML.exists():
        raise typer.BadParameter("catalog/chronologies.yaml не найден")
    chronologies = yaml.safe_load(CHRONOLOGIES_YAML.read_text())
    universal = next((c for c in chronologies if c.get("id") == "universal"), None)
    if not universal:
        raise typer.BadParameter("В chronologies.yaml нет universal хронологии")
    eras = universal.get("eras", [])
    if era:
        eras = [e for e in eras if e.get("id") == era]
        if not eras:
            raise typer.BadParameter(f"Эпоха {era} не найдена")

    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    for e in eras:
        slice_ = _bp_to_slice(e.get("climate_slice_bp"))
        if slice_ is None:
            typer.echo(f"  ⚠ {e['id']}: нет climate_slice_bp, пропуск")
            continue
        _process_era(e["id"], slice_, bio_only)


if __name__ == "__main__":
    app()
