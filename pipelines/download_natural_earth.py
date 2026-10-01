"""Скачивание Natural Earth (10m) для современных географических ориентиров.

Тянет реки, озёра, крупные города и подписи гор/областей. Обрезает по bbox.
Сохраняет в один файл `data/processed/geography.geojson` с features,
имеющими свойство `geo_type` ∈ {river, lake, city, region_label}.

Использование:
    uv run python -m pipelines.download_natural_earth
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import geopandas as gpd
import httpx
import typer
from shapely.geometry import LineString, MultiLineString, box
from tenacity import retry, stop_after_attempt, wait_exponential

from pipelines.bbox import BBOX

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "natural_earth"
PROCESSED_GEOJSON = ROOT / "data" / "processed" / "geography.geojson"

NACISCDN = "https://naciscdn.org/naturalearth/10m"
ARCHIVES = {
    "rivers":         f"{NACISCDN}/physical/ne_10m_rivers_lake_centerlines.zip",
    "lakes":          f"{NACISCDN}/physical/ne_10m_lakes.zip",
    "populated":      f"{NACISCDN}/cultural/ne_10m_populated_places.zip",
    "regions_points": f"{NACISCDN}/physical/ne_10m_geography_regions_points.zip",
    "regions_polys":  f"{NACISCDN}/physical/ne_10m_geography_regions_polys.zip",
    "marine_polys":   f"{NACISCDN}/physical/ne_10m_geography_marine_polys.zip",
    "borders":        f"{NACISCDN}/cultural/ne_10m_admin_0_boundary_lines_land.zip",
    "countries":      f"{NACISCDN}/cultural/ne_10m_admin_0_countries.zip",
    "roads":          f"{NACISCDN}/cultural/ne_10m_roads.zip",
    # Регионы 1-го уровня (провинции, области, штаты) — только для build_search_index,
    # в geography.geojson не идут.
    "admin1":         f"{NACISCDN}/cultural/ne_10m_admin_1_states_provinces.zip",
}

# Главные fields для каждой категории
RIVER_FIELDS = ["name", "name_ru", "scalerank", "featurecla"]
LAKE_FIELDS = ["name", "name_ru", "scalerank", "featurecla"]
CITY_FIELDS = ["name", "nameascii", "name_ru", "adm0name", "scalerank", "pop_max"]
REGION_FIELDS = ["name", "name_ru", "featurecla", "region", "scalerank"]
PHYSICAL_FIELDS = ["name", "name_ru", "featurecla", "region", "scalerank", "min_zoom"]
MARINE_FIELDS = ["name", "name_ru", "featurecla", "scalerank", "min_zoom"]
BORDER_FIELDS = ["featurecla", "min_zoom"]
ROAD_FIELDS = ["type", "scalerank", "continent", "name"]
COUNTRY_FIELDS = ["name", "name_ru", "name_long", "admin", "iso_a3", "continent", "subregion"]

# Группировка featurecla → наш geo_type для физических зон
FEATURECLA_TO_GEO_TYPE = {
    "Range/mtn":     "mountain",
    "Foothills":     "mountain",
    "Gorge":         "mountain",
    "Plateau":       "plateau",
    "Mesa":          "plateau",
    "Tundra":        "tundra",
    "Lowland":       "lowland",
    "Plain":         "lowland",
    "Valley":        "lowland",
    "Basin":         "lowland",
    "Delta":         "lowland",
    "Depression":    "lowland",
    "Desert":        "desert",
    "Wetlands":      "wetlands",
    "Island":        "island",
    "Island group":  "island",
    "Peninsula":     "peninsula",
    "Pen/cape":      "peninsula",
    "Isthmus":       "peninsula",
    "Coast":         "coast",
    "Geoarea":       "geoarea",
}

app = typer.Typer(add_completion=False, help=__doc__)


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=4, max=60))
def _download(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        typer.echo(f"  • уже есть: {dest.name} ({dest.stat().st_size / 1e6:.1f} МБ)")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    typer.echo(f"  ↓ {url}")
    with httpx.stream("GET", url, follow_redirects=True, timeout=60.0) as r:
        r.raise_for_status()
        with dest.open("wb") as f:
            for chunk in r.iter_bytes(chunk_size=1 << 18):
                f.write(chunk)


def _unzip(zip_path: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(target)


def _read_shp(folder: Path, fields: list[str]) -> gpd.GeoDataFrame:
    shp = next(folder.glob("*.shp"))
    gdf = gpd.read_file(shp)
    if gdf.crs is None or gdf.crs.to_epsg() != 4326:
        gdf = gdf.to_crs("EPSG:4326")
    # Лоуэркейс полей: NE использует разные регистры в разных датасетах
    gdf.columns = [c.lower() for c in gdf.columns]
    available = [f for f in fields if f in gdf.columns]
    cols = ["geometry"] + available
    return gdf[cols].copy()


def _clip_to_bbox(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    bbox_geom = box(*BBOX.as_tuple())
    return gdf.clip(bbox_geom)


def _iter_segments(geom):
    if isinstance(geom, LineString):
        yield geom
    elif isinstance(geom, MultiLineString):
        for sub in geom.geoms:
            yield sub


def _river_mouth(segments: list[LineString]) -> tuple[float, float] | None:
    """Истинное устье из набора сегментов: пара (start_i, end_j) на максимальном
    расстоянии — end_j это устье."""
    if not segments:
        return None
    starts = [s.coords[0] for s in segments]
    ends = [s.coords[-1] for s in segments]
    best = (-1.0, ends[0])
    for s in starts:
        for e in ends:
            d = (s[0] - e[0]) ** 2 + (s[1] - e[1]) ** 2
            if d > best[0]:
                best = (d, e)
    return best[1]


def _normalize_river_geometries(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Реверсирует развёрнутые подсегменты в LineString/MultiLineString рек так,
    чтобы все они шли upstream → downstream. После этого MapLibre line-placement
    рисует стрелки в естественном направлении течения.

    NE местами кодирует подсегмент задом наперёд (Donau seg2: Братислава→Бавария
    вместо Бавария→Братислава). Сначала собираем все сегменты по name_ru через
    все фичи (Donau + Danube → Дунай), находим устье как самую удалённую от любого
    стартa точку среди концов. Затем для каждого подсегмента: если его start
    ближе к устью, чем end, — переворачиваем."""
    by_name: dict[str, list[LineString]] = {}
    for _, row in gdf.iterrows():
        if row.geometry is None or row.geometry.is_empty:
            continue
        nm = row.get("name_ru") or row.get("name") or ""
        if not nm:
            continue
        for s in _iter_segments(row.geometry):
            by_name.setdefault(nm, []).append(s)
    mouths = {nm: _river_mouth(segs) for nm, segs in by_name.items() if len(segs) > 1}
    if not mouths:
        return gdf

    flipped = 0
    new_geoms = []
    for _, row in gdf.iterrows():
        g = row.geometry
        if g is None or g.is_empty:
            new_geoms.append(g)
            continue
        nm = row.get("name_ru") or row.get("name") or ""
        mouth = mouths.get(nm)
        if mouth is None:
            new_geoms.append(g)
            continue
        new_segs = []
        any_flip = False
        for seg in _iter_segments(g):
            cs, ce = seg.coords[0], seg.coords[-1]
            d_s = (cs[0] - mouth[0]) ** 2 + (cs[1] - mouth[1]) ** 2
            d_e = (ce[0] - mouth[0]) ** 2 + (ce[1] - mouth[1]) ** 2
            if d_s < d_e:  # start ближе к устью → сегмент развёрнут
                new_segs.append(LineString(list(seg.coords)[::-1]))
                any_flip = True
                flipped += 1
            else:
                new_segs.append(seg)
        if not any_flip:
            new_geoms.append(g)
        elif len(new_segs) == 1:
            new_geoms.append(new_segs[0])
        else:
            new_geoms.append(MultiLineString(new_segs))
    typer.echo(f"  reversed sub-segments: {flipped}")
    out = gdf.copy()
    out.geometry = new_geoms
    return out


def _to_features(gdf: gpd.GeoDataFrame, geo_type: str, name_keys: list[str]) -> list[dict]:
    features = []
    for _, row in gdf.iterrows():
        if row.geometry is None or row.geometry.is_empty:
            continue
        # Имя — берём первое непустое из name_keys
        name = ""
        for k in name_keys:
            v = row.get(k) if k in row else None
            if v and isinstance(v, str) and v.strip():
                name = v.strip()
                break
        props: dict[str, object] = {"geo_type": geo_type, "name": name}
        for col in row.index:
            if col == "geometry":
                continue
            v = row[col]
            if v is None:
                continue
            try:
                if isinstance(v, float) and (v != v):  # NaN
                    continue
                props[col] = v if isinstance(v, (str, int, float, bool)) else str(v)
            except Exception:
                continue
        features.append(
            {
                "type": "Feature",
                "geometry": json.loads(gpd.GeoSeries([row.geometry]).to_json())["features"][0]["geometry"],
                "properties": props,
            }
        )
    return features


@app.command()
def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    PROCESSED_GEOJSON.parent.mkdir(parents=True, exist_ok=True)

    typer.echo("==> Скачивание Natural Earth 10m")
    folders: dict[str, Path] = {}
    for key, url in ARCHIVES.items():
        zip_path = RAW_DIR / f"{key}.zip"
        _download(url, zip_path)
        unzip_dir = RAW_DIR / key
        if not unzip_dir.exists() or not any(unzip_dir.iterdir()):
            _unzip(zip_path, unzip_dir)
        folders[key] = unzip_dir

    typer.echo("==> Чтение и обрезка по bbox")
    rivers = _clip_to_bbox(_read_shp(folders["rivers"], RIVER_FIELDS))
    rivers = _normalize_river_geometries(rivers)
    lakes = _clip_to_bbox(_read_shp(folders["lakes"], LAKE_FIELDS))
    cities_all = _read_shp(folders["populated"], CITY_FIELDS)
    cities = _clip_to_bbox(cities_all[cities_all.get("scalerank", 99).fillna(99).astype(int) <= 4])

    # Геофизические полигоны (горы, плато, долины, пустыни и т. д.)
    physical = _clip_to_bbox(_read_shp(folders["regions_polys"], PHYSICAL_FIELDS))
    physical = physical[physical["featurecla"].astype(str).isin(FEATURECLA_TO_GEO_TYPE)].copy()
    physical["_geo_type"] = physical["featurecla"].map(FEATURECLA_TO_GEO_TYPE)

    # Морские объекты (моря, заливы, проливы)
    marine = _clip_to_bbox(_read_shp(folders["marine_polys"], MARINE_FIELDS))

    # Границы и страны
    borders = _clip_to_bbox(_read_shp(folders["borders"], BORDER_FIELDS))
    countries = _clip_to_bbox(_read_shp(folders["countries"], COUNTRY_FIELDS))

    # Современные дороги: всё кроме Track / Beltway / Ferry / Bypass —
    # это мелочь, для глобального ориентира не нужны.
    roads_all = _read_shp(folders["roads"], ROAD_FIELDS)
    road_drop = {"Track", "Beltway", "Bypass", "Ferry Route", "Ferry, seasonal"}
    roads = _clip_to_bbox(roads_all[~roads_all["type"].astype(str).isin(road_drop)])

    typer.echo(
        f"  rivers={len(rivers)}, lakes={len(lakes)}, cities={len(cities)}, "
        f"physical={len(physical)}, marine={len(marine)}, "
        f"borders={len(borders)}, countries={len(countries)}, "
        f"roads={len(roads)}"
    )

    features = []
    features += _to_features(rivers, "river",        ["name_ru", "name"])
    features += _to_features(lakes,  "lake",         ["name_ru", "name"])
    features += _to_features(cities, "city",         ["name_ru", "name", "nameascii"])
    features += _to_features(marine, "marine",       ["name_ru", "name"])
    features += _to_features(roads,  "road",         ["name", "type"])

    # Границы стран — сами линии
    features += _to_features(borders, "country_border", [])
    # Страны — добавляем как Point по centroid'у для подписей
    for _, row in countries.iterrows():
        if row.geometry is None or row.geometry.is_empty:
            continue
        c = row.geometry.representative_point()
        name_ru = row.get("name_ru") or ""
        name = row.get("name") or row.get("name_long") or ""
        label = (name_ru if name_ru else name).strip()
        if not label:
            continue
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [c.x, c.y]},
                "properties": {
                    "geo_type": "country_label",
                    "name": label,
                    "name_en": name,
                    "iso_a3": str(row.get("iso_a3", "")),
                },
            }
        )

    # Физические полигоны: каждому свой geo_type из FEATURECLA_TO_GEO_TYPE
    for _, row in physical.iterrows():
        if row.geometry is None or row.geometry.is_empty:
            continue
        gtype = row["_geo_type"]
        name = ""
        for k in ("name_ru", "name"):
            v = row.get(k)
            if v and isinstance(v, str) and v.strip():
                name = v.strip()
                break
        props = {"geo_type": gtype, "name": name, "featurecla": str(row.get("featurecla", ""))}
        for col in ("scalerank", "min_zoom", "region"):
            if col in row and row[col] is not None:
                v = row[col]
                if isinstance(v, float) and (v != v):
                    continue
                props[col] = v if isinstance(v, (str, int, float, bool)) else str(v)
        features.append(
            {
                "type": "Feature",
                "geometry": json.loads(
                    gpd.GeoSeries([row.geometry]).to_json()
                )["features"][0]["geometry"],
                "properties": props,
            }
        )

    out = {"type": "FeatureCollection", "features": features}
    PROCESSED_GEOJSON.write_text(json.dumps(out, ensure_ascii=False))
    size_mb = PROCESSED_GEOJSON.stat().st_size / 1e6
    typer.echo(f"  ✓ {PROCESSED_GEOJSON.relative_to(ROOT)}  ({size_mb:.1f} МБ, {len(features)} объектов)")


if __name__ == "__main__":
    app()
