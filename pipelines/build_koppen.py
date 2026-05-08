"""Вычисление Кеппен-Гейгер из помесячных T и осадков (Peel et al. 2007).

Читает 12 файлов tavg_MM.tif и prec_MM.tif из data/processed/<source>/
(по умолчанию worldclim — современный климат). Вычисляет категорию
климата для каждого пикселя по 30 классам Кеппена. Назначает RGB
по стандартной палитре. Сохраняет COG → MBTiles → PMTiles.

Использование:
    uv run python -m pipelines.build_koppen                       # современный
    uv run python -m pipelines.build_koppen --source worldclim    # явно
    uv run python -m pipelines.build_koppen --source chelsa_lgm   # палеоклимат (если будет)

Алгоритм — Peel, Finlayson & McMahon 2007 (Updated world map of the
Köppen-Geiger climate classification).
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np
import rasterio
import rioxarray  # noqa: F401
import typer
import xarray as xr
from rasterio.enums import Resampling
from rasterio.warp import calculate_default_transform, reproject

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
OUT_DIR = ROOT / "data" / "processed" / "koppen"
PMTILES_DIR = ROOT / "data" / "pmtiles"

# Кеппен-классы и стандартная палитра (по картам Beck/Peel)
KOPPEN_LABELS = {
    1:  ("Af",  "#0000fe"), 2:  ("Am",  "#0078ff"),
    3:  ("Aw",  "#46aaff"), 4:  ("As",  "#46aaff"),
    5:  ("BWh", "#ff0000"), 6:  ("BWk", "#ff9696"),
    7:  ("BSh", "#f5a500"), 8:  ("BSk", "#ffdc64"),
    9:  ("Csa", "#ffff00"), 10: ("Csb", "#c8c800"), 11: ("Csc", "#969600"),
    12: ("Cwa", "#96ff96"), 13: ("Cwb", "#64c864"), 14: ("Cwc", "#329632"),
    15: ("Cfa", "#c8ff50"), 16: ("Cfb", "#64ff50"), 17: ("Cfc", "#32c800"),
    18: ("Dsa", "#ff00ff"), 19: ("Dsb", "#c800c8"), 20: ("Dsc", "#963296"), 21: ("Dsd", "#966496"),
    22: ("Dwa", "#abb1ff"), 23: ("Dwb", "#5a77db"), 24: ("Dwc", "#4c51b5"), 25: ("Dwd", "#320087"),
    26: ("Dfa", "#00ffff"), 27: ("Dfb", "#38c6ff"), 28: ("Dfc", "#007e7e"), 29: ("Dfd", "#00465f"),
    30: ("ET",  "#b2b2b2"), 31: ("EF",  "#686868"),
}
NODATA = 0

app = typer.Typer(add_completion=False, help=__doc__)


def _hex_to_rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _stack_months(folder: Path, var: str) -> np.ndarray:
    """Возвращает 3D массив (12, H, W) для T или Pr."""
    arrs = []
    for m in range(1, 13):
        path = folder / f"{var}_{m:02d}.tif"
        if not path.exists():
            raise FileNotFoundError(path)
        da = xr.open_dataarray(path, engine="rasterio").squeeze()
        arrs.append(da.values.astype("float32"))
    return np.stack(arrs, axis=0), da


def _is_summer_north(lat_grid: np.ndarray) -> np.ndarray:
    """Маска месяцев апрель-сентябрь (для северного полушария — лето).
    Возвращает (12, H, W) bool. Для южного полушария наоборот."""
    summer = np.zeros((12, *lat_grid.shape), dtype=bool)
    north = lat_grid >= 0
    for m in range(12):
        # m=0..11 → месяц 1..12; апрель=3, сентябрь=8
        in_apr_sep = 3 <= m <= 8
        summer[m] = (north & in_apr_sep) | (~north & ~in_apr_sep)
    return summer


def _classify_koppen(t: np.ndarray, p: np.ndarray, lat_grid: np.ndarray) -> np.ndarray:
    """t: (12, H, W) °C; p: (12, H, W) мм; lat_grid: (H, W) широта.
    Возвращает (H, W) с кодами классов 1..31, или 0 если NaN."""
    valid = ~(np.isnan(t).any(axis=0) | np.isnan(p).any(axis=0))

    t_min   = np.nanmin(t, axis=0)   # самый холодный месяц
    t_max   = np.nanmax(t, axis=0)   # самый тёплый
    t_avg   = np.nanmean(t, axis=0)
    n_t10   = np.nansum(t >= 10, axis=0)  # число месяцев с T >= 10
    p_year  = np.nansum(p, axis=0)
    p_min   = np.nanmin(p, axis=0)

    summer = _is_summer_north(lat_grid)
    winter = ~summer
    p_summer = np.where(summer, p, 0).sum(axis=0)
    p_winter = np.where(winter, p, 0).sum(axis=0)
    p_summer_min = np.where(summer, p, np.inf).min(axis=0)
    p_winter_min = np.where(winter, p, np.inf).min(axis=0)
    p_summer_max = np.where(summer, p, -np.inf).max(axis=0)
    p_winter_max = np.where(winter, p, -np.inf).max(axis=0)

    # Порог сухости B (Peel 2007)
    # Если ≥70% осадков летом: 20*T+280
    # Если ≥70% осадков зимой: 20*T
    # Иначе:                    20*T+140
    summer_share = p_summer / np.where(p_year > 0, p_year, 1)
    p_thresh = np.where(
        summer_share >= 0.7, 20 * t_avg + 280,
        np.where(summer_share <= 0.3, 20 * t_avg, 20 * t_avg + 140),
    )

    out = np.zeros(t_min.shape, dtype="uint8")

    # ===== B (сухой) проверяется ПЕРВЫМ (важно: Кеппен)
    is_B = valid & (p_year < p_thresh)
    is_BW = is_B & (p_year < 0.5 * p_thresh)
    is_BS = is_B & ~is_BW
    is_h  = t_avg >= 18
    out = np.where(is_BW &  is_h, 5, out)   # BWh
    out = np.where(is_BW & ~is_h, 6, out)   # BWk
    out = np.where(is_BS &  is_h, 7, out)   # BSh
    out = np.where(is_BS & ~is_h, 8, out)   # BSk

    # ===== A (тропический): T_min >= 18, не B
    is_A = valid & ~is_B & (t_min >= 18)
    is_Af = is_A & (p_min >= 60)
    is_Am = is_A & ~is_Af & (p_min >= (100 - p_year / 25))
    is_Aw = is_A & ~is_Af & ~is_Am & (p_winter_min < p_summer_min)
    is_As = is_A & ~is_Af & ~is_Am & ~is_Aw
    out = np.where(is_Af, 1, out)
    out = np.where(is_Am, 2, out)
    out = np.where(is_Aw, 3, out)
    out = np.where(is_As, 4, out)

    # ===== C (умеренный): -3 < t_min < 18, t_max >= 10, не B
    is_C = valid & ~is_B & (t_min > -3) & (t_min < 18) & (t_max >= 10)
    # Сухой сезон
    is_Cs = is_C & (p_summer_min < 30) & (p_summer_min < p_winter_max / 3)
    is_Cw = is_C & ~is_Cs & (p_summer_max >= 10 * p_winter_min)
    is_Cf = is_C & ~is_Cs & ~is_Cw
    # Подразделение по T
    a = t_max >= 22
    b = ~a & (n_t10 >= 4)
    c = ~a & ~b
    out = np.where(is_Cs & a, 9,  out)  # Csa
    out = np.where(is_Cs & b, 10, out)  # Csb
    out = np.where(is_Cs & c, 11, out)  # Csc
    out = np.where(is_Cw & a, 12, out)  # Cwa
    out = np.where(is_Cw & b, 13, out)  # Cwb
    out = np.where(is_Cw & c, 14, out)  # Cwc
    out = np.where(is_Cf & a, 15, out)  # Cfa
    out = np.where(is_Cf & b, 16, out)  # Cfb
    out = np.where(is_Cf & c, 17, out)  # Cfc

    # ===== D (континентальный): t_min <= -3, t_max >= 10, не B
    is_D = valid & ~is_B & (t_min <= -3) & (t_max >= 10)
    is_Ds = is_D & (p_summer_min < 30) & (p_summer_min < p_winter_max / 3)
    is_Dw = is_D & ~is_Ds & (p_summer_max >= 10 * p_winter_min)
    is_Df = is_D & ~is_Ds & ~is_Dw
    d = t_min < -38
    a_d = a & ~d
    b_d = b & ~d
    c_d = c & ~d
    out = np.where(is_Ds & a_d, 18, out)  # Dsa
    out = np.where(is_Ds & b_d, 19, out)  # Dsb
    out = np.where(is_Ds & c_d, 20, out)  # Dsc
    out = np.where(is_Ds & d,   21, out)  # Dsd
    out = np.where(is_Dw & a_d, 22, out)  # Dwa
    out = np.where(is_Dw & b_d, 23, out)  # Dwb
    out = np.where(is_Dw & c_d, 24, out)  # Dwc
    out = np.where(is_Dw & d,   25, out)  # Dwd
    out = np.where(is_Df & a_d, 26, out)  # Dfa
    out = np.where(is_Df & b_d, 27, out)  # Dfb
    out = np.where(is_Df & c_d, 28, out)  # Dfc
    out = np.where(is_Df & d,   29, out)  # Dfd

    # ===== E (полярный): t_max < 10
    is_E = valid & (t_max < 10)
    out = np.where(is_E & (t_max >= 0), 30, out)  # ET
    out = np.where(is_E & (t_max <  0), 31, out)  # EF

    return out


def _to_rgb(class_arr: np.ndarray) -> np.ndarray:
    h, w = class_arr.shape
    rgba = np.zeros((h, w, 4), dtype="uint8")
    for code, (_, hex_color) in KOPPEN_LABELS.items():
        mask = class_arr == code
        if not mask.any():
            continue
        r, g, b = _hex_to_rgb(hex_color)
        rgba[mask] = [r, g, b, 220]
    return rgba


def _save_rgb_geotiff(rgba: np.ndarray, ref_da: xr.DataArray, dst: Path) -> None:
    h, w = rgba.shape[:2]
    profile = {
        "driver": "GTiff",
        "height": h,
        "width": w,
        "count": 4,
        "dtype": "uint8",
        "crs": ref_da.rio.crs.to_wkt() if ref_da.rio.crs else "EPSG:4326",
        "transform": ref_da.rio.transform(),
        "compress": "DEFLATE",
        "tiled": True,
        "photometric": "RGB",
    }
    dst.parent.mkdir(parents=True, exist_ok=True)
    with rasterio.open(dst, "w", **profile) as out:
        for b in range(4):
            out.write(rgba[:, :, b], b + 1)


def _to_web_mercator(src: Path, dst: Path) -> None:
    """Explicit dst_transform по полным границам Web Mercator (избегает gap у антимеридиана)."""
    from rasterio.transform import from_bounds
    WM_X = 20037508.342789244
    WM_Y = 20037508.342789244
    with rasterio.open(src) as s:
        in_w = s.width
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
         "--zoom-levels", "1..7", "--format", "PNG", "--title", layer_name],
        check=True,
    )
    if shutil.which("pmtiles"):
        if pmtiles.exists():
            pmtiles.unlink()
        subprocess.run(["pmtiles", "convert", str(mbtiles), str(pmtiles)], check=True)


@app.command()
def main(
    source: str = typer.Option("worldclim", help="Поддиректория в data/processed/"),
    out_name: str = typer.Option("koppen", help="Имя итогового PMTiles"),
    t_prefix: str = typer.Option("tavg", help="Префикс файлов T: tavg (WorldClim) | tas (CHELSA)"),
    p_prefix: str = typer.Option("prec", help="Префикс файлов P: prec (WorldClim) | pr (CHELSA)"),
    t_scale: float = typer.Option(1.0, help="T scale (CHELSA: 0.1)"),
    t_offset: float = typer.Option(0.0, help="T offset °C (CHELSA: -273.15 для K→°C)"),
    p_scale: float = typer.Option(1.0, help="P scale (CHELSA: 0.1)"),
) -> None:
    src_folder = PROCESSED_DIR / source
    if not src_folder.exists():
        raise typer.BadParameter(
            f"Нет {src_folder.relative_to(ROOT)} — сначала запусти download/обработку климата"
        )
    typer.echo(f"==> Кеппен-Гейгер из {source}")
    t, ref_da = _stack_months(src_folder, t_prefix)
    p, _     = _stack_months(src_folder, p_prefix)
    # CHELSA-TraCE21k: tas в K×10, pr в mm×10. Конвертация в °C / mm.
    if t_scale != 1.0 or t_offset != 0.0:
        t = t * t_scale + t_offset
    if p_scale != 1.0:
        p = p * p_scale
    h, w = t.shape[1:]
    typer.echo(f"  • сетка {h}×{w}")

    # Координаты широт по референсной DataArray
    ys = ref_da.y.values  # (H,)
    lat_grid = np.broadcast_to(ys[:, None], (h, w))

    typer.echo("  • классификация…")
    classes = _classify_koppen(t, p, lat_grid)
    n_classes = len(np.unique(classes))
    typer.echo(f"  • найдено классов: {n_classes}")

    typer.echo("  • RGB → COG")
    rgba = _to_rgb(classes)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rgb_tif    = OUT_DIR / f"{out_name}_rgb.tif"
    rgb_3857   = OUT_DIR / f"{out_name}_rgb_3857.tif"
    mbtiles    = PMTILES_DIR / f"{out_name}.mbtiles"
    pmtiles    = PMTILES_DIR / f"{out_name}.pmtiles"

    _save_rgb_geotiff(rgba, ref_da, rgb_tif)
    _to_web_mercator(rgb_tif, rgb_3857)
    PMTILES_DIR.mkdir(parents=True, exist_ok=True)
    _build_pmtiles(rgb_3857, mbtiles, pmtiles, out_name)
    typer.echo(f"  ✓ {pmtiles.relative_to(ROOT)}")


if __name__ == "__main__":
    app()
