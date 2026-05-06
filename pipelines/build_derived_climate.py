"""Производные климат-индексы из помесячных T и осадков, обработка по тайлам.

Вычисляет глобальные слои на сетке 17400×43200 без OOM, читая и записывая
через rasterio Windows блоками 2048×2048.

Слои:
- bio_1, bio_4, bio_5, bio_6, bio_7
- bio_8..bio_11 (T по кварталам)
- bio_12..bio_19 (осадки и кварталы)
- gdd10, veg_days, aridity (Thornthwaite)

Использование:
    uv run python -m pipelines.build_derived_climate
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import rasterio
import typer
from rasterio.windows import Window

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed" / "worldclim"
TILE = 2048

LAYER_NAMES = [
    "bio_1", "bio_4_recalc", "bio_5", "bio_6", "bio_7",
    "bio_8", "bio_9", "bio_10", "bio_11",
    "bio_12", "bio_13", "bio_14", "bio_15_recalc",
    "bio_16", "bio_17", "bio_18", "bio_19",
    "gdd10", "veg_days", "aridity",
]

app = typer.Typer(add_completion=False, help=__doc__)


def _open_month(var: str, month: int) -> rasterio.DatasetReader:
    return rasterio.open(PROCESSED_DIR / f"{var}_{month:02d}.tif")


def _compute_tile(tavg: np.ndarray, prec: np.ndarray) -> dict[str, np.ndarray]:
    """tavg и prec — (12, h, w). Возвращает dict {имя_слоя: 2D-массив h×w}."""
    out: dict[str, np.ndarray] = {}

    # ----- T статистика
    out["bio_1"]        = np.nanmean(tavg, axis=0)
    out["bio_4_recalc"] = np.nanstd(tavg, axis=0) * 100
    out["bio_5"]        = np.nanmax(tavg, axis=0)
    out["bio_6"]        = np.nanmin(tavg, axis=0)
    out["bio_7"]        = out["bio_5"] - out["bio_6"]

    # ----- Кварталы по T и P (12 трёхмесячных окон)
    p_q = np.stack([prec[(i + np.arange(3)) % 12].sum(axis=0) for i in range(12)], axis=0)
    t_q = np.stack([tavg[(i + np.arange(3)) % 12].mean(axis=0) for i in range(12)], axis=0)

    wettest_q = np.argmax(p_q, axis=0)
    driest_q  = np.argmin(p_q, axis=0)
    warmest_q = np.argmax(t_q, axis=0)
    coldest_q = np.argmin(t_q, axis=0)

    def _take(q, idx):
        return np.take_along_axis(q, idx[None, ...], axis=0)[0]

    out["bio_8"]  = _take(t_q, wettest_q)
    out["bio_9"]  = _take(t_q, driest_q)
    out["bio_10"] = _take(t_q, warmest_q)
    out["bio_11"] = _take(t_q, coldest_q)

    out["bio_12"]        = np.nansum(prec, axis=0)
    out["bio_13"]        = np.nanmax(prec, axis=0)
    out["bio_14"]        = np.nanmin(prec, axis=0)
    p_mean               = np.nanmean(prec, axis=0)
    out["bio_15_recalc"] = 100 * np.nanstd(prec, axis=0) / np.where(p_mean > 0, p_mean, 1)
    out["bio_16"]        = _take(p_q, wettest_q)
    out["bio_17"]        = _take(p_q, driest_q)
    out["bio_18"]        = _take(p_q, warmest_q)
    out["bio_19"]        = _take(p_q, coldest_q)

    # ----- Сельхоз индексы
    out["gdd10"] = np.where(tavg > 10, (tavg - 10) * 30, 0).sum(axis=0)
    out["veg_days"] = (tavg > 5).sum(axis=0).astype("float32") * 30

    # Thornthwaite annual PET
    monthly_heat = np.where(tavg > 0, (tavg / 5.0) ** 1.514, 0.0)
    I = monthly_heat.sum(axis=0)
    a = 6.75e-7 * I**3 - 7.71e-5 * I**2 + 1.79e-2 * I + 0.49
    pet = np.zeros_like(tavg)
    for m in range(12):
        valid = tavg[m] > 0
        with np.errstate(invalid="ignore", divide="ignore"):
            pet[m] = np.where(
                valid,
                16.0 * (10.0 * tavg[m] / np.where(I > 0, I, 1)) ** a,
                0.0,
            )
    pet[np.isnan(pet)] = 0.0
    pet_year = pet.sum(axis=0)
    aridity = out["bio_12"] / np.where(pet_year > 0, pet_year, 1)
    out["aridity"] = np.clip(aridity, 0, 5)

    return out


@app.command()
def main() -> None:
    typer.echo("==> Открываю 24 источников tif")
    tavg_srcs = [_open_month("tavg", m) for m in range(1, 13)]
    prec_srcs = [_open_month("prec", m) for m in range(1, 13)]

    h, w = tavg_srcs[0].height, tavg_srcs[0].width
    profile = tavg_srcs[0].profile.copy()
    profile.update(
        dtype="float32",
        compress="DEFLATE",
        tiled=True,
        BIGTIFF="IF_SAFER",
        nodata=None,
        count=1,
    )
    typer.echo(f"  • сетка {h}×{w}, тайл {TILE}×{TILE}")

    # Открываем destination для всех слоёв
    dsts = {}
    for name in LAYER_NAMES:
        dst_path = PROCESSED_DIR / f"{name}.tif"
        dsts[name] = rasterio.open(dst_path, "w", **profile)

    typer.echo("==> Обработка по тайлам")
    n_tiles_y = (h + TILE - 1) // TILE
    n_tiles_x = (w + TILE - 1) // TILE
    total = n_tiles_y * n_tiles_x
    done = 0
    for ty in range(n_tiles_y):
        for tx in range(n_tiles_x):
            x = tx * TILE
            y = ty * TILE
            tw = min(TILE, w - x)
            th = min(TILE, h - y)
            window = Window(x, y, tw, th)
            tavg = np.stack([s.read(1, window=window).astype("float32") for s in tavg_srcs])
            prec = np.stack([s.read(1, window=window).astype("float32") for s in prec_srcs])
            results = _compute_tile(tavg, prec)
            for name, arr in results.items():
                dsts[name].write(arr.astype("float32"), 1, window=window)
            done += 1
            if done % 20 == 0 or done == total:
                typer.echo(f"  • {done}/{total} тайлов")

    for s in tavg_srcs + prec_srcs:
        s.close()
    for d in dsts.values():
        d.close()

    typer.echo("==> Готово.")
    n_files = sum(1 for p in PROCESSED_DIR.glob("*.tif"))
    total_mb = sum(p.stat().st_size for p in PROCESSED_DIR.glob("*.tif")) / 1e6
    typer.echo(f"   processed/worldclim/: {n_files} файлов, {total_mb:.0f} МБ")


if __name__ == "__main__":
    app()
