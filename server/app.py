"""FastAPI-микро-сервер для climatograph и раздачи статических файлов.

Endpoints:
- GET /climatograph?lat=&lon=&era=  → 12 месяцев T (°C) и Pr (мм)
- GET /eras                          → список эпох из catalog/eras.yaml
- POST /elevation_profile             → высоты DEM в N точках (профиль линейки)
- GET /places?q=                     → локальный поиск мест (Natural Earth)
- GET /geocode?q=, /geocode/shape, /geocode/reverse → прокси OSM Nominatim
- GET /pmtiles/{name}                → раздача PMTiles (с поддержкой Range)
- GET /                              → web/index.html
- GET /{path:path}                   → статика из web/
"""
from __future__ import annotations

import json
import math
import re
import threading
import time
import unicodedata
from collections import OrderedDict
from pathlib import Path
from typing import Any

import httpx
import numpy as np
import rasterio
import rioxarray  # noqa: F401
import xarray as xr
import yaml
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from shapely.geometry import Point, shape  # noqa: F401

ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = ROOT / "web"
PMTILES_DIR = ROOT / "data" / "pmtiles"
WORLDCLIM_DIR = ROOT / "data" / "processed" / "worldclim"
DEM_DIR = ROOT / "data" / "processed" / "dem"
SOILS_DIR = ROOT / "data" / "processed" / "soils"
BIOMES_FILE = ROOT / "data" / "processed" / "biomes.geojson"
GEOGRAPHY_FILE = ROOT / "data" / "processed" / "geography.geojson"
CHELSA_PALEO_DIR = ROOT / "data" / "processed" / "chelsa_trace21k"
CRU_STD_DIR = ROOT / "data" / "processed" / "cru_std"
SEARCH_PLACES_FILE = ROOT / "data" / "processed" / "search_places.geojson"
ERAS_YAML = ROOT / "catalog" / "eras.yaml"
CHRONOLOGIES_YAML = ROOT / "catalog" / "chronologies.yaml"

app = FastAPI(title="ethno-carty")
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"]
)

_TIF_CACHE: dict[Path, xr.DataArray] = {}
_BIOMES: list[tuple[dict, Any]] | None = None  # (props, shapely-geom)
_RIVERS_INDEX: dict[str, list[dict]] | None = None  # name → list of full features


def _open_tif(path: Path) -> xr.DataArray:
    if path not in _TIF_CACHE:
        _TIF_CACHE[path] = xr.open_dataarray(path, engine="rasterio").squeeze()
    return _TIF_CACHE[path]


def _sample(da: xr.DataArray, lat: float, lon: float) -> float | None:
    try:
        v = da.sel(x=lon, y=lat, method="nearest").values
    except Exception:
        return None
    f = float(v)
    if np.isnan(f) or f < -1e30:
        return None
    return f


def _load_biomes() -> list[tuple[dict, Any]]:
    """Загружает RESOLVE Ecoregions 2017 для PIP-теста.
    Кэшируется в памяти; первый запрос ~0.3 сек на 831 полигон.
    """
    global _BIOMES
    if _BIOMES is not None:
        return _BIOMES
    if not BIOMES_FILE.exists():
        _BIOMES = []
        return _BIOMES
    data = json.loads(BIOMES_FILE.read_text())
    _BIOMES = [
        (f.get("properties", {}) or {}, shape(f["geometry"]))
        for f in data.get("features", [])
        if f.get("geometry")
    ]
    return _BIOMES


def _biome_at(lon: float, lat: float) -> dict | None:
    """Находит экорегион (полигон Olson 2001), в котором лежит точка.
    Возвращает {biome_num, biome_name, eco_name, realm}.
    """
    p = Point(lon, lat)
    for props, geom in _load_biomes():
        if geom.contains(p):
            return {
                "biome_num":  props.get("BIOME_NUM"),
                "biome_name": props.get("BIOME_NAME"),
                "eco_name":   props.get("ECO_NAME"),
                "realm":      props.get("REALM"),
            }
    return None


def _resolve_era_dates(era: dict) -> dict:
    """Глобальные даты эпохи (макрозоны удалены, regional_dates больше не используются)."""
    return {
        "date_start": era.get("date_start"),
        "date_end": era.get("date_end"),
        "climate_slice_bp": era.get("climate_slice_bp"),
        "is_regional": False,
    }


def _load_rivers_index() -> dict[str, list[dict]]:
    """Индекс рек из geography.geojson по name и name_ru → полные геометрии (не-обрезанные)."""
    global _RIVERS_INDEX
    if _RIVERS_INDEX is not None:
        return _RIVERS_INDEX
    idx: dict[str, list[dict]] = {}
    if GEOGRAPHY_FILE.exists():
        data = json.loads(GEOGRAPHY_FILE.read_text())
        for f in data.get("features", []):
            p = f.get("properties") or {}
            if p.get("geo_type") != "river":
                continue
            for key in (p.get("name"), p.get("name_ru")):
                if key:
                    idx.setdefault(key, []).append(f)
    _RIVERS_INDEX = idx
    return idx


@app.get("/river_geometry")
def river_geometry(
    name: str = Query(...),
    name_ru: str | None = Query(None),
) -> dict:
    """Возвращает исток/устье реки. NE может разрезать одну реку на несколько фич с
    разными `name` (Donau / Danube), но единым `name_ru` (Дунай). Если name_ru задан
    и матчит несколько — объединяем: source/mouth = пара (start_i, end_j) на максимальном
    расстоянии (соответствует крайним точкам цепочки русел)."""
    idx = _load_rivers_index()
    if name_ru and name_ru in idx and len(idx[name_ru]) >= 1:
        candidates = idx[name_ru]
    else:
        candidates = idx.get(name, [])
    if not candidates:
        raise HTTPException(404, f"river not found: {name}")

    # Собираем все подсегменты со всех фич (NE может разрезать одну реку на несколько
    # фич с разным name; внутри MultiLineString подсегменты тоже могут быть в произвольном
    # порядке). После нормализации в pipeline каждый подсегмент уже идёт upstream→downstream,
    # но сами подсегменты в storage-порядке — нет, поэтому нельзя брать просто first/last
    # vertex flat-списка.
    def _segments(geom: dict) -> list[list[list[float]]]:
        t = geom.get("type")
        if t == "LineString":
            c = geom["coordinates"]
            return [c] if len(c) >= 2 else []
        if t == "MultiLineString":
            return [c for c in geom["coordinates"] if len(c) >= 2]
        return []

    starts: list[list[float]] = []
    ends: list[list[float]] = []
    props_one = candidates[0].get("properties") or {}
    for f in candidates:
        for seg in _segments(f.get("geometry") or {}):
            starts.append(seg[0])
            ends.append(seg[-1])
    if not starts:
        raise HTTPException(404, "no LineString geometry")

    # Истинный исток / устье = пара (start_i, end_j) с максимальным расстоянием.
    # После нормализации в pipeline это будет: исток = вершина, не являющаяся ничьим
    # концом, устье = вершина, не являющаяся ничьим началом.
    best = (-1.0, starts[0], ends[0])
    for s in starts:
        for e in ends:
            d = (s[0] - e[0]) ** 2 + (s[1] - e[1]) ** 2
            if d > best[0]:
                best = (d, s, e)
    return {
        "name": props_one.get("name"),
        "name_ru": props_one.get("name_ru"),
        "source": best[1],
        "mouth": best[2],
    }


@app.get("/sketches")
def sketches_list() -> list[dict]:
    """Список временных GeoJSON-эскизов в catalog/sketches/.
    Для исследовательских overlay'ев, которые не идут в основной vectors.pmtiles."""
    sketches_dir = ROOT / "catalog" / "sketches"
    out: list[dict] = []
    if not sketches_dir.exists():
        return out
    for p in sorted(sketches_dir.glob("*.geojson")):
        try:
            data = json.loads(p.read_text())
            out.append({
                "file": p.name,
                "name": data.get("name") or p.stem,
                "description": data.get("description"),
                "feature_count": len(data.get("features", [])),
            })
        except Exception:
            pass
    return out


@app.get("/sketches/{name}")
def sketch_file(name: str) -> FileResponse:
    """Отдача конкретного эскиза по имени файла."""
    if not name.endswith(".geojson") or "/" in name or ".." in name:
        raise HTTPException(400, "Только *.geojson, без подкаталогов.")
    path = ROOT / "catalog" / "sketches" / name
    if not path.exists():
        raise HTTPException(404)
    return FileResponse(path, media_type="application/json")


@app.get("/eras")
def get_eras() -> list[dict[str, Any]]:
    """Backward-compatible: возвращает эпохи из универсальной хронологии."""
    chrono = _load_chronologies()
    universal = next((c for c in chrono if c["id"] == "universal"), None)
    return universal["eras"] if universal else []


@app.get("/chronologies")
def get_chronologies() -> list[dict[str, Any]]:
    """Все доступные хронологии (universal, russia, china, ...)."""
    return _load_chronologies()


def _load_chronologies() -> list[dict[str, Any]]:
    if CHRONOLOGIES_YAML.exists():
        return yaml.safe_load(CHRONOLOGIES_YAML.read_text())
    # Fallback: старый eras.yaml как universal
    if ERAS_YAML.exists():
        return [
            {
                "id": "universal",
                "name_ru": "Универсальная",
                "eras": yaml.safe_load(ERAS_YAML.read_text()),
            }
        ]
    return []


# WRB код → имя (Most-Probable WRB taxonomic class в TAXNWRB ISRIC SoilGrids 2017).
# Полные 118 классов из TAXNWRB_250m_ll.tif.csv от ISRIC: Reference Soil Group +
# Principal Qualifier (например, Haplic Chernozems, Vertic Luvisols).
WRB_NAMES_RU = {
    1: "Haplic Acrisols (акрисоли)",
    2: "Haplic Acrisols (Alumic) (акрисоли)",
    3: "Haplic Acrisols (Ferric) (акрисоли)",
    4: "Haplic Acrisols (Humic) (акрисоли)",
    5: "Plinthic Acrisols (акрисоли)",
    6: "Vetic Acrisols (акрисоли)",
    7: "Haplic Albeluvisols (альбелювисоли)",
    8: "Histic Albeluvisols (альбелювисоли)",
    9: "Umbric Albeluvisols (альбелювисоли)",
    10: "Cutanic Alisols (алисоли)",
    11: "Haplic Alisols (алисоли)",
    12: "Aluandic Andosols (андосоли)",
    13: "Haplic Andosols (андосоли)",
    14: "Vitric Andosols (андосоли)",
    15: "Albic Arenosols (арeносоли)",
    16: "Ferralic Arenosols (арeносоли)",
    17: "Haplic Arenosols (арeносоли)",
    18: "Haplic Arenosols (Calcaric) (арeносоли)",
    19: "Hypoluvic Arenosols (арeносоли)",
    20: "Protic Arenosols (арeносоли)",
    21: "Haplic Calcisols (калькисоли)",
    22: "Haplic Calcisols (Sodic) (калькисоли)",
    23: "Luvic Calcisols (калькисоли)",
    24: "Petric Calcisols (калькисоли)",
    25: "Endogleyic Cambisols (камбисоли)",
    26: "Ferralic Cambisols (камбисоли)",
    27: "Haplic Cambisols (камбисоли)",
    28: "Haplic Cambisols (Calcaric) (камбисоли)",
    29: "Haplic Cambisols (Chromic) (камбисоли)",
    30: "Haplic Cambisols (Dystric) (камбисоли)",
    31: "Haplic Cambisols (Eutric) (камбисоли)",
    32: "Haplic Cambisols (Humic) (камбисоли)",
    33: "Haplic Cambisols (Sodic) (камбисоли)",
    34: "Leptic Cambisols (камбисоли)",
    35: "Vertic Cambisols (камбисоли)",
    36: "Calcic Chernozems (чернозёмы)",
    37: "Haplic Chernozems (чернозёмы)",
    38: "Luvic Chernozems (чернозёмы)",
    39: "Haplic Cryosols (мерзлотные)",
    40: "Turbic Cryosols (мерзлотные)",
    41: "Vitric Cryosols (мерзлотные)",
    42: "Petric Durisols (дурисоли)",
    43: "Acric Ferralsols (ферральсоли)",
    44: "Haplic Ferralsols (ферральсоли)",
    45: "Haplic Ferralsols (Rhodic) (ферральсоли)",
    46: "Haplic Ferralsols (Xanthic) (ферральсоли)",
    47: "Umbric Ferralsols (ферральсоли)",
    48: "Haplic Fluvisols (аллювий)",
    49: "Haplic Fluvisols (Arenic, аллювий)",
    50: "Haplic Fluvisols (Calcaric, аллювий)",
    51: "Haplic Fluvisols (Dystric, аллювий)",
    52: "Haplic Fluvisols (Eutric, аллювий)",
    53: "Calcic Gleysols (глеесоли)",
    54: "Haplic Gleysols (глеесоли)",
    55: "Haplic Gleysols (Dystric) (глеесоли)",
    56: "Haplic Gleysols (Eutric) (глеесоли)",
    57: "Mollic Gleysols (глеесоли)",
    58: "Umbric Gleysols (глеесоли)",
    59: "Calcic Gypsisols (гипсисоли)",
    60: "Haplic Gypsisols (гипсисоли)",
    61: "Calcic Histosols (торфы)",
    62: "Cryic Histosols (торфы)",
    63: "Fibric Histosols (торфы)",
    64: "Hemic Histosols (торфы)",
    65: "Sapric Histosols (торфы)",
    66: "Calcic Kastanozems (каштаноземы)",
    67: "Haplic Kastanozems (каштаноземы)",
    68: "Haplic Leptosols (маломощные)",
    69: "Haplic Leptosols (Eutric) (маломощные)",
    70: "Lithic Leptosols (маломощные)",
    71: "Mollic Leptosols (маломощные)",
    72: "Rendzic Leptosols (маломощные)",
    73: "Haplic Lixisols (ликсисоли)",
    74: "Haplic Lixisols (Chromic) (ликсисоли)",
    75: "Haplic Lixisols (Ferric) (ликсисоли)",
    76: "Albic Luvisols (бурые лесные)",
    77: "Calcic Luvisols (бурые лесные)",
    78: "Gleyic Luvisols (бурые лесные)",
    79: "Haplic Luvisols (бурые лесные)",
    80: "Haplic Luvisols (Chromic) (бурые лесные)",
    81: "Haplic Luvisols (Ferric) (бурые лесные)",
    82: "Leptic Luvisols (бурые лесные)",
    83: "Stagnic Luvisols (бурые лесные)",
    84: "Vertic Luvisols (бурые лесные)",
    85: "Alic Nitisols (нитисоли)",
    86: "Haplic Nitisols (Rhodic) (нитисоли)",
    87: "Haplic Phaeozems (серые лесные)",
    88: "Leptic Phaeozems (серые лесные)",
    89: "Luvic Phaeozems (серые лесные)",
    90: "Endogleyic Planosols (планосоли)",
    91: "Haplic Planosols (Dystric) (планосоли)",
    92: "Haplic Planosols (Eutric) (планосоли)",
    93: "Luvic Planosols (планосоли)",
    94: "Solodic Planosols (планосоли)",
    95: "Acric Plinthosols (плинтосоли)",
    96: "Lixic Plinthosols (плинтосоли)",
    97: "Gleyic Podzols (подзолы)",
    98: "Haplic Podzols (подзолы)",
    99: "Aric Regosols (регосоли)",
    100: "Calcaric Regosols (регосоли)",
    101: "Haplic Regosols (Dystric) (регосоли)",
    102: "Haplic Regosols (Eutric) (регосоли)",
    103: "Haplic Regosols (Sodic) (регосоли)",
    104: "Leptic Regosols (регосоли)",
    105: "Gypsic Solonchaks (солончаки)",
    106: "Haplic Solonchaks (солончаки)",
    107: "Haplic Solonchaks (Sodic) (солончаки)",
    108: "Calcic Solonetz (солонцы)",
    109: "Gleyic Solonetz (солонцы)",
    110: "Haplic Solonetz (солонцы)",
    111: "Mollic Solonetz (солонцы)",
    112: "Luvic Stagnosols (стагносоли)",
    113: "Haplic Umbrisols (умбрисоли)",
    114: "Leptic Umbrisols (умбрисоли)",
    115: "Calcic Vertisols (вертисоли)",
    116: "Haplic Vertisols (вертисоли)",
    117: "Haplic Vertisols (Eutric) (вертисоли)",
    118: "Mollic Vertisols (вертисоли)",
}


def _paleo_climate_paths(year_ce: int) -> tuple[Path, Path] | None:
    """Возвращает (tas_dir, pr_dir) для CHELSA-среза, либо None если нет данных.
    Структура: data/processed/chelsa_trace21k/<year_ce>/{tas|pr}_NN.tif.
    """
    folder = CHELSA_PALEO_DIR / str(year_ce)
    if not folder.exists():
        return None
    # Проверим наличие хоть одного месяца (tas_01).
    if not (folder / "tas_01.tif").exists():
        return None
    return folder, folder


@app.get("/climatograph")
def climatograph(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    era: str = Query("era_b"),
    year_ce: int | None = Query(None, description="Год CE для палеоклимата (CHELSA-TraCE21k); если не указан — WorldClim"),
) -> JSONResponse:
    """12 значений T и Pr.
    - year_ce не указан → WorldClim 1970-2000 (как было до v2).
    - year_ce указан → ближайший доступный CHELSA-TraCE21k срез из time_axis.
    """
    if not WORLDCLIM_DIR.exists():
        raise HTTPException(503, "Климатические данные ещё не подготовлены.")

    eras_data = yaml.safe_load(ERAS_YAML.read_text())
    era_obj = next((e for e in eras_data if e["id"] == era), None)
    era_resolved = _resolve_era_dates(era_obj) if era_obj else {}

    # Источник данных: WorldClim современный или CHELSA палео-срез.
    used_year_ce: int | None = None
    source_label = "WorldClim 2.1 (1970–2000)"
    paleo_dir: Path | None = None
    if year_ce is not None:
        from pipelines.time_axis import is_present_day, nearest_stop, year_ce_to_human
        nearest_year, _timestep = nearest_stop(year_ce)
        if not is_present_day(nearest_year):
            paths = _paleo_climate_paths(nearest_year)
            if paths is not None:
                paleo_dir, _ = paths
                used_year_ce = nearest_year
                source_label = f"CHELSA-TraCE21k {year_ce_to_human(nearest_year)}"

    t_values: list[float | None] = []
    p_values: list[float | None] = []
    for m in range(1, 13):
        if paleo_dir is not None:
            t_path = paleo_dir / f"tas_{m:02d}.tif"
            p_path = paleo_dir / f"pr_{m:02d}.tif"
        else:
            t_path = WORLDCLIM_DIR / f"tavg_{m:02d}.tif"
            p_path = WORLDCLIM_DIR / f"prec_{m:02d}.tif"
        if not (t_path.exists() and p_path.exists()):
            raise HTTPException(503, f"Нет данных за месяц {m} ({t_path}).")
        tv = _sample(_open_tif(t_path), lat, lon)
        pv = _sample(_open_tif(p_path), lat, lon)
        # CHELSA-TraCE21k: tas в K×10 → °C; pr уже в mm/month (без скейла).
        if paleo_dir is not None and tv is not None:
            tv = tv / 10.0 - 273.15
        t_values.append(tv)
        p_values.append(pv)

    # Дополнительные сводные показатели — рельеф, почва, био-индексы.
    # Все опциональны: если COG нет, поле = null.
    def _safe_sample(path: Path) -> float | None:
        if not path.exists():
            return None
        try:
            return _sample(_open_tif(path), lat, lon)
        except Exception:
            return None

    # CRU TS межгодовая вариативность T и P (1901–2022, по-месячно std).
    # Только когда читаем WorldClim — CHELSA-палео имеет другой временной охват.
    t_std: list[float | None] = []
    p_std: list[float | None] = []
    if paleo_dir is None and CRU_STD_DIR.exists():
        for m in range(1, 13):
            t_std.append(_safe_sample(CRU_STD_DIR / f"tmp_std_{m:02d}.tif"))
            p_std.append(_safe_sample(CRU_STD_DIR / f"pre_std_{m:02d}.tif"))

    elevation_m = _safe_sample(DEM_DIR / "elevation.tif")
    slope_deg = _safe_sample(DEM_DIR / "slope.tif")
    soil_v = _safe_sample(SOILS_DIR / "soiltype.tif")
    soil_code = int(soil_v) if soil_v is not None else None
    gdd_10 = _safe_sample(WORLDCLIM_DIR / "gdd10.tif")
    veg_days = _safe_sample(WORLDCLIM_DIR / "veg_days.tif")
    aridity = _safe_sample(WORLDCLIM_DIR / "aridity.tif")
    bio_1 = _safe_sample(WORLDCLIM_DIR / "bio_1.tif")
    bio_12 = _safe_sample(WORLDCLIM_DIR / "bio_12.tif")
    biome = _biome_at(lon, lat)

    return JSONResponse(
        {
            "lat": lat,
            "lon": lon,
            "era": era,
            "era_resolved": era_resolved,
            "source": source_label,
            "year_ce": used_year_ce,
            "months": list(range(1, 13)),
            "t_celsius": t_values,
            "p_mm": p_values,
            "t_std": t_std,
            "p_std": p_std,
            "elevation_m": elevation_m,
            "slope_deg": slope_deg,
            "soil_code": soil_code,
            "soil_name": WRB_NAMES_RU.get(soil_code) if soil_code else None,
            "gdd_10": gdd_10,
            "veg_days": veg_days,
            "aridity": aridity,
            "bio_1": bio_1,
            "bio_12": bio_12,
            "biome": biome,
        }
    )


@app.get("/hyde_at")
def hyde_at(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    year_label: str = Query(..., description="Метка года HYDE: 10000BC, 3000BC, 1000BC, 0AD, 1000AD, 1500AD, 1700AD, 1900AD, 2000AD"),
) -> JSONResponse:
    """Сэмпл трёх HYDE-переменных в точке: popd / cropland / grazing для year_label."""
    HYDE_DIR = ROOT / "data" / "processed" / "hyde"
    out: dict[str, Any] = {"year_label": year_label}
    for var in ("popd", "cropland", "grazing"):
        path = HYDE_DIR / f"{var}_{year_label}.tif"
        if not path.exists():
            out[var] = None
            continue
        try:
            out[var] = _sample(_open_tif(path), lat, lon)
        except Exception:
            out[var] = None
    return JSONResponse(out)


@app.get("/biome_beyer")
def biome_beyer(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    year_ce: int = Query(...),
) -> JSONResponse:
    """Сэмпл палеобиома Beyer 2020 (BIOME4 класс) в точке."""
    from pipelines.time_axis import nearest_stop
    nearest_year, _ = nearest_stop(year_ce)
    path = ROOT / "data" / "processed" / "biomes_beyer" / f"{nearest_year}.tif"
    if not path.exists():
        return JSONResponse({"year_ce": nearest_year, "biome_code": None})
    try:
        v = _sample(_open_tif(path), lat, lon)
        code = int(v) if v is not None else None
    except Exception:
        code = None
    return JSONResponse({"year_ce": nearest_year, "biome_code": code})


@app.get("/paleo_bio")
def paleo_bio(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    year_ce: int = Query(...),
) -> JSONResponse:
    """Сэмпл четырёх палео-bio переменных в точке для сравнения с современными.
    Округляет year_ce до ближайшего стопа TIME_AXIS."""
    from pipelines.time_axis import nearest_stop
    nearest_year, _ = nearest_stop(year_ce)
    folder = CHELSA_PALEO_DIR / str(nearest_year)
    files = {
        "bio_1":  "bio01.tif",
        "bio_4":  "bio04.tif",
        "bio_12": "bio12.tif",
        "bio_15": "bio15.tif",
    }
    out: dict[str, Any] = {"year_ce": nearest_year}
    for name, fname in files.items():
        path = folder / fname
        if not path.exists():
            out[name] = None
            continue
        try:
            out[name] = _sample(_open_tif(path), lat, lon)
        except Exception:
            out[name] = None
    return JSONResponse(out)


@app.get("/time_axis")
def time_axis() -> JSONResponse:
    """Список 15 дискретных стопов ([year_ce, timestep, human_label, has_data])
    для UI-слайдера палео-режима."""
    from pipelines.time_axis import TIME_AXIS, year_ce_to_human
    out = []
    for year_ce, timestep in TIME_AXIS:
        # has_data == «есть хоть один палео-bio PMTiles» (для UI-слайдера достаточно).
        # Полный климатограф требует tas/pr — отдельная проверка не нужна
        # на этом эндпойнте: если пользователь кликнет 2× по карте без
        # tas/pr, /climatograph вернёт 503 и фронт покажет ошибку.
        has_data = year_ce == 1990 or any(
            (PMTILES_DIR / f"{var}_paleo_{year_ce}.pmtiles").exists()
            for var in ("bio_1", "bio_4", "bio_12", "bio_15")
        )
        out.append({
            "year_ce": year_ce,
            "timestep": timestep,
            "label": year_ce_to_human(year_ce),
            "has_data": has_data,
        })
    return JSONResponse(out)


@app.get("/elevation")
def elevation(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
) -> JSONResponse:
    """Возвращает высоту (м) и крутизну склона (°) в точке.
    Источник: GMTED2010 30 arc-sec (~1 км).
    """
    elev_tif = DEM_DIR / "elevation.tif"
    slope_tif = DEM_DIR / "slope.tif"
    if not elev_tif.exists():
        raise HTTPException(503, "DEM ещё не подготовлен (запустите download_dem).")
    elev_v = _sample(_open_tif(elev_tif), lat, lon)
    slope_v = _sample(_open_tif(slope_tif), lat, lon) if slope_tif.exists() else None
    return JSONResponse({
        "lat": lat,
        "lon": lon,
        "elevation_m": elev_v,
        "slope_deg": slope_v,
        "source": "GMTED2010 30 arc-sec (USGS)",
    })


class ElevationProfileRequest(BaseModel):
    points: list[tuple[float, float]]  # [[lon, lat], ...] — уже по дуге большого круга


_ELEV_DS: Any = None
_ELEV_LOCK = threading.Lock()  # rasterio-датасет не потокобезопасен


@app.post("/elevation_profile")
def elevation_profile(req: ElevationProfileRequest) -> JSONResponse:
    """Высоты GMTED2010 в точках профиля линейки. Точки готовит фронт
    (равномерно по длине геодезической линии), сервер только сэмплирует растр.
    Над морем GMTED даёт 0, за пределами покрытия (южнее 60° ю. ш.) — null.
    """
    global _ELEV_DS
    if len(req.points) > 2000:
        raise HTTPException(400, "не больше 2000 точек")
    elev_tif = DEM_DIR / "elevation.tif"
    if not elev_tif.exists():
        raise HTTPException(503, "DEM ещё не подготовлен (запустите download_dem).")
    pts = [(((lon + 180) % 360) - 180, lat) for lon, lat in req.points]
    with _ELEV_LOCK:
        if _ELEV_DS is None:
            _ELEV_DS = rasterio.open(elev_tif)
        ds = _ELEV_DS
        b = ds.bounds
        inside = [b.left <= x <= b.right and b.bottom <= y <= b.top for x, y in pts]
        values = [int(v[0]) for v in ds.sample(
            [p for p, ok in zip(pts, inside, strict=True) if ok])]
    it = iter(values)
    out = []
    for ok in inside:
        v = next(it) if ok else None
        out.append(None if v is None or v == ds.nodata else v)
    return JSONResponse({"elevation_m": out, "source": "GMTED2010 30 arc-sec (USGS)"})


# ─── Поиск мест ─────────────────────────────────────────────────────────────
# Два источника: локальный индекс Natural Earth (мгновенно, по мере ввода) и
# OSM Nominatim (по Enter: провинции, мелкие города, всё остальное).

_PLACES: list[dict] | None = None
_PLACES_BY_ID: dict[str, dict] = {}
_PLACES_LOCK = threading.Lock()  # подсказки летят пачкой при наборе — грузим индекс один раз


def _norm(s: str) -> str:
    """Нормализация для сравнения: регистр, ё→е, без диакритики и пунктуации."""
    s = unicodedata.normalize("NFKD", s.lower().replace("ё", "е"))
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return re.sub(r"[\W_]+", " ", s).strip()


def _load_places() -> list[dict]:
    with _PLACES_LOCK:
        return _PLACES if _PLACES is not None else _read_places()


def _read_places() -> list[dict]:
    global _PLACES
    if not SEARCH_PLACES_FILE.exists():
        raise HTTPException(
            503, "Индекс поиска не собран (uv run python -m pipelines.build_search_index).")
    feats = json.loads(SEARCH_PLACES_FILE.read_text())["features"]
    places = []
    for f in feats:
        p = f["properties"]
        names = [p.get("name_ru"), p.get("name"), p.get("name_en"), *(p.get("alt_names") or [])]
        weight = 10 - p.get("scalerank", 10) + (0.3 * math.log10(p["pop"]) if p.get("pop") else 0)
        norms = sorted({_norm(n) for n in names if n})
        places.append({"norms": norms, "weight": weight, "props": p})
        _PLACES_BY_ID[p["id"]] = f
    _PLACES = places
    return places


def _match_rank(q: str, norms: list[str]) -> int | None:
    """0 — точное совпадение, 1 — начало названия, 2 — начало слова, 3 — подстрока."""
    best = None
    for n in norms:
        if n == q:
            return 0
        if n.startswith(q):
            r = 1
        elif f" {q}" in f" {n}":
            r = 2
        elif len(q) >= 3 and q in n:
            r = 3
        else:
            continue
        best = r if best is None else min(best, r)
    return best


@app.get("/places")
def places_search(q: str = Query(..., min_length=1), limit: int = Query(8, le=30)) -> JSONResponse:
    """Подсказки по локальному индексу (страны, города, горы, моря, реки…)."""
    nq = _norm(q)
    if not nq:
        return JSONResponse([])
    hits = []
    for e in _load_places():
        r = _match_rank(nq, e["norms"])
        if r is not None:
            hits.append((r, -e["weight"], e["props"]))
    hits.sort(key=lambda h: (h[0], h[1]))
    return JSONResponse([{**p, "source": "ne"} for _, _, p in hits[:limit]])


@app.get("/places/{pid}")
def places_feature(pid: str) -> JSONResponse:
    """Геометрия объекта из локального индекса — для подсветки на карте."""
    _load_places()
    f = _PLACES_BY_ID.get(pid)
    if not f:
        raise HTTPException(404)
    return JSONResponse(f)


NOMINATIM_URL = "https://nominatim.openstreetmap.org"
# Политика Nominatim: осмысленный User-Agent, ≤ 1 запроса/сек, кэш, без автодополнения
# (поэтому фронт ходит сюда только по Enter / явному действию).
NOMINATIM_UA = "ethno-carty/0.1 (local historical research map)"
_NOMINATIM_LOCK = threading.Lock()
_NOMINATIM_LAST = 0.0
_NOMINATIM_CACHE: OrderedDict[str, Any] = OrderedDict()

# addresstype / type Nominatim → подпись по-русски
OSM_KIND_RU = {
    "country": "страна", "state": "регион / провинция", "region": "регион",
    "province": "провинция", "county": "округ / район", "municipality": "муниципалитет",
    "state_district": "округ", "district": "район", "borough": "район",
    "city_district": "район города", "suburb": "район города", "quarter": "квартал",
    "neighbourhood": "квартал", "city": "город", "town": "город", "village": "село",
    "hamlet": "деревня", "isolated_dwelling": "хутор", "locality": "урочище",
    "island": "остров", "islet": "островок", "archipelago": "архипелаг",
    "peak": "вершина", "volcano": "вулкан", "mountain_range": "горный хребет",
    "ridge": "хребет", "saddle": "перевал", "valley": "долина", "plateau": "плато",
    "river": "река", "stream": "ручей", "canal": "канал", "lake": "озеро",
    "water": "водоём", "reservoir": "водохранилище", "bay": "залив", "strait": "пролив",
    "sea": "море", "ocean": "океан", "peninsula": "полуостров", "cape": "мыс",
    "desert": "пустыня", "glacier": "ледник", "wetland": "болото", "wood": "лес",
    "forest": "лес", "national_park": "нацпарк", "protected_area": "охраняемая территория",
    "archaeological_site": "археологический памятник", "castle": "замок",
    "fort": "крепость", "ruins": "руины", "monument": "памятник",
    "road": "дорога", "aerodrome": "аэропорт", "building": "здание", "house": "дом",
}


def _nominatim(path: str, params: dict[str, Any]) -> Any:
    global _NOMINATIM_LAST
    params = {**params, "accept-language": "ru,en"}
    key = path + "?" + "&".join(f"{k}={params[k]}" for k in sorted(params))
    if key in _NOMINATIM_CACHE:
        _NOMINATIM_CACHE.move_to_end(key)
        return _NOMINATIM_CACHE[key]
    with _NOMINATIM_LOCK:
        wait = 1.1 - (time.monotonic() - _NOMINATIM_LAST)
        if wait > 0:
            time.sleep(wait)
        try:
            r = httpx.get(f"{NOMINATIM_URL}{path}", params=params,
                          headers={"User-Agent": NOMINATIM_UA}, timeout=20)
        except httpx.HTTPError as e:
            raise HTTPException(502, f"OSM Nominatim недоступен: {e}") from e
        finally:
            _NOMINATIM_LAST = time.monotonic()
    if r.status_code != 200:
        raise HTTPException(502, f"OSM Nominatim ответил {r.status_code}")
    data = r.json()
    _NOMINATIM_CACHE[key] = data
    while len(_NOMINATIM_CACHE) > 500:
        _NOMINATIM_CACHE.popitem(last=False)
    return data


def _osm_place(item: dict) -> dict:
    """Нормализованный результат Nominatim (jsonv2 + addressdetails + extratags)."""
    s, n, w, e = (float(x) for x in item["boundingbox"])
    kind = item.get("addresstype") or item.get("type")
    addr = item.get("address") or {}
    extra = item.get("extratags") or {}
    pop = extra.get("population")
    return {
        "source": "osm",
        "id": f"osm_{item['osm_type'][0].upper()}{item['osm_id']}",
        "osm_type": item["osm_type"][0].upper(),
        "osm_id": item["osm_id"],
        "name": item.get("name") or item["display_name"].split(",")[0],
        "display_name": item["display_name"],
        "kind_ru": OSM_KIND_RU.get(kind) or OSM_KIND_RU.get(item.get("type")) or kind,
        "context": addr.get("country"),
        "lat": float(item["lat"]),
        "lon": float(item["lon"]),
        "bbox": [w, s, e, n],
        "pop": int(pop) if pop and str(pop).isdigit() else None,
        "wikipedia": extra.get("wikipedia"),
        "wikidata": extra.get("wikidata"),
    }


@app.get("/geocode")
def geocode(q: str = Query(..., min_length=2)) -> JSONResponse:
    """Поиск по всему миру через OSM Nominatim: города, провинции, природные объекты."""
    data = _nominatim("/search", {"q": q, "format": "jsonv2", "limit": 10,
                                  "addressdetails": 1, "extratags": 1})
    return JSONResponse([_osm_place(it) for it in data])


@app.get("/geocode/shape")
def geocode_shape(
    osm_type: str = Query(..., pattern="^[NWR]$"),
    osm_id: int = Query(...),
    tol: float = Query(0.005, ge=0, le=0.5),
) -> JSONResponse:
    """Контур объекта OSM (граница провинции, русло реки) — для подсветки."""
    data = _nominatim("/lookup", {"osm_ids": f"{osm_type}{osm_id}", "format": "geojson",
                                  "polygon_geojson": 1, "polygon_threshold": tol})
    feats = data.get("features") or []
    if not feats:
        raise HTTPException(404)
    return JSONResponse({"type": "Feature", "properties": {}, "geometry": feats[0]["geometry"]})


@app.get("/geocode/reverse")
def geocode_reverse(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
) -> JSONResponse:
    """«Что здесь сейчас?» — современная адм. принадлежность точки (OSM Nominatim)."""
    data = _nominatim("/reverse", {"lat": round(lat, 5), "lon": round(lon, 5), "format": "jsonv2",
                                   "zoom": 10, "addressdetails": 1})
    if "error" in data:
        return JSONResponse({"lat": lat, "lon": lon, "hierarchy": [], "display_name": None})
    addr = data.get("address") or {}
    # От крупного к мелкому; берём только административные уровни.
    levels = ["country", "region", "state", "province", "state_district", "county",
              "municipality", "city", "town", "village", "hamlet"]
    hierarchy = []
    for lvl in levels:
        v = addr.get(lvl)
        if v and v not in [h["name"] for h in hierarchy]:
            hierarchy.append({"level": OSM_KIND_RU.get(lvl, lvl), "name": v})
    return JSONResponse({
        "lat": lat, "lon": lon,
        "display_name": data.get("display_name"),
        "hierarchy": hierarchy,
    })


@app.get("/soiltype")
def soiltype(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
) -> JSONResponse:
    """Возвращает категорию почвы (WRB) в точке.
    Источник: ISRIC SoilGrids 2017 (250m).
    """
    src = SOILS_DIR / "soiltype.tif"
    if not src.exists():
        raise HTTPException(503, "Почвы ещё не подготовлены (запустите download_soils).")
    code = _sample(_open_tif(src), lat, lon)
    code_int = int(code) if code is not None else None
    return JSONResponse({
        "lat": lat,
        "lon": lon,
        "wrb_code": code_int,
        "wrb_name": WRB_NAMES_RU.get(code_int, "?") if code_int else None,
        "source": "ISRIC SoilGrids 2017 — TAXNWRB",
    })


@app.api_route("/pmtiles/{name}", methods=["GET", "HEAD"])
def serve_pmtiles(name: str, request: Request) -> Response:
    if "/" in name or ".." in name:
        raise HTTPException(400, "bad name")
    path = PMTILES_DIR / name
    if not path.exists():
        raise HTTPException(404)
    file_size = path.stat().st_size
    range_header = request.headers.get("range")
    if range_header and range_header.startswith("bytes="):
        spec = range_header[len("bytes="):]
        start_s, _, end_s = spec.partition("-")
        start = int(start_s) if start_s else 0
        end = int(end_s) if end_s else file_size - 1
        end = min(end, file_size - 1)
        length = end - start + 1
        with path.open("rb") as f:
            f.seek(start)
            data = f.read(length)
        headers = {
            "Content-Range": f"bytes {start}-{end}/{file_size}",
            "Accept-Ranges": "bytes",
            "Content-Length": str(length),
        }
        return Response(data, status_code=206, headers=headers,
                        media_type="application/octet-stream")
    return FileResponse(path, media_type="application/octet-stream",
                        headers={"Accept-Ranges": "bytes"})


if WEB_DIR.exists():
    app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
