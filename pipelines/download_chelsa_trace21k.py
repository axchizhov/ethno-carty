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

import rasterio
import rasterio.windows
import typer
import yaml
from rasterio.windows import Window

from pipelines.bbox import BBOX

ROOT = Path(__file__).resolve().parents[1]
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


def _vsi_url(key: str) -> str:
    return f"/vsicurl/{BUCKET}/{key}"


DOWNSAMPLE = 10  # 30 arc-sec × 10 → 5 arc-min, ~10 км на пиксель.
# Для zoom 1-7 PMTiles этого достаточно; уменьшает файлы в ~100 раз
# (с ~470 МБ до ~5 МБ кропированных).


def _crop_remote(remote_url: str, dst: Path) -> bool:
    """Открывает remote GeoTIFF через /vsicurl/, читает window по BBOX
    сразу с downsample (out_shape), сохраняет локально.
    """
    if dst.exists():
        return True
    try:
        with rasterio.open(remote_url) as src:
            win = rasterio.windows.from_bounds(
                BBOX.west, BBOX.south, BBOX.east, BBOX.north,
                transform=src.transform,
            )
            win = win.intersection(Window(0, 0, src.width, src.height))
            win = win.round_offsets(op="floor").round_lengths(op="ceil")
            new_h = max(int(win.height) // DOWNSAMPLE, 1)
            new_w = max(int(win.width)  // DOWNSAMPLE, 1)
            # out_shape делает downsample при чтении (avg/nearest по resampling)
            from rasterio.enums import Resampling
            data = src.read(
                1, window=win, out_shape=(new_h, new_w),
                resampling=Resampling.average,
            )
            new_transform = src.window_transform(win) * src.window_transform(win).scale(
                int(win.width) / new_w, int(win.height) / new_h
            )
            profile = {
                "driver": "GTiff",
                "height": new_h,
                "width": new_w,
                "count": 1,
                "dtype": data.dtype,
                "crs": src.crs,
                "transform": new_transform,
                "compress": "DEFLATE",
                "tiled": True,
                "nodata": src.nodata,
            }
            dst.parent.mkdir(parents=True, exist_ok=True)
            with rasterio.open(dst, "w", **profile) as out:
                out.write(data, 1)
        return True
    except Exception as e:
        typer.echo(f"  ⚠ {remote_url}: {e}")
        if dst.exists():
            dst.unlink()
        return False


def _process_era(era_id: str, slice_: int, bio_only: bool) -> int:
    """Качает все нужные файлы для одной эпохи."""
    out_dir = PROCESSED_DIR / era_id
    out_dir.mkdir(parents=True, exist_ok=True)
    typer.echo(f"==> {era_id}  (timestep {slice_})")

    n_ok = 0
    # bio variables — 4 файла
    for bio in BIO_VARS:
        key = f"bio/CHELSA_TraCE21k_{bio}_{slice_}_V1.0.tif"
        dst = out_dir / f"{bio}.tif"
        if _crop_remote(_vsi_url(key), dst):
            n_ok += 1
            typer.echo(f"  ✓ {bio}.tif  ({dst.stat().st_size / 1e6:.1f} МБ)")

    if bio_only:
        return n_ok

    # tas (mean) = (tasmax + tasmin) / 2 — считается локально
    # pr — 12 месяцев
    import numpy as np
    for m in MONTHS:
        # pr
        key_pr = f"pr/CHELSA_TraCE21k_pr_{m}_{slice_}_V1.0.tif"
        dst_pr = out_dir / f"pr_{m:02d}.tif"
        if _crop_remote(_vsi_url(key_pr), dst_pr):
            n_ok += 1

        # tas mean: средняя из tasmax/tasmin
        dst_tas = out_dir / f"tas_{m:02d}.tif"
        if dst_tas.exists():
            n_ok += 1
            continue
        tasmax_url = _vsi_url(f"tasmax/CHELSA_TraCE21k_tasmax_{m}_{slice_}_V1.0.tif")
        tasmin_url = _vsi_url(f"tasmin/CHELSA_TraCE21k_tasmin_{m}_{slice_}_V1.0.tif")
        try:
            with rasterio.open(tasmax_url) as src_max:
                win = rasterio.windows.from_bounds(
                    BBOX.west, BBOX.south, BBOX.east, BBOX.north,
                    transform=src_max.transform,
                )
                win = win.intersection(Window(0, 0, src_max.width, src_max.height))
                win = win.round_offsets(op="floor").round_lengths(op="ceil")
                data_max = src_max.read(1, window=win).astype("float32")
                ref = src_max
                new_transform = src_max.window_transform(win)
            with rasterio.open(tasmin_url) as src_min:
                data_min = src_min.read(1, window=Window(
                    int(win.col_off), int(win.row_off), int(win.width), int(win.height)
                )).astype("float32")
            tas_mean = (data_max + data_min) / 2.0
            profile = {
                "driver": "GTiff",
                "height": int(win.height),
                "width": int(win.width),
                "count": 1,
                "dtype": "float32",
                "crs": ref.crs,
                "transform": new_transform,
                "compress": "DEFLATE",
                "tiled": True,
                "nodata": ref.nodata,
            }
            with rasterio.open(dst_tas, "w", **profile) as out:
                out.write(tas_mean, 1)
            n_ok += 1
        except Exception as e:
            typer.echo(f"  ⚠ tas_{m:02d}: {e}")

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
