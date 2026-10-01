"""Локальный индекс поиска мест (строка поиска в UI, endpoint /places).

Собирает из уже скачанных архивов Natural Earth 10m (data/raw/natural_earth/,
см. download_natural_earth) один файл `data/processed/search_places.geojson`:
страны, регионы 1-го уровня (провинции, области, штаты — admin-1), города,
физико-географические области (горы, плато, пустыни,
полуострова, острова…), моря/заливы/проливы, реки и озёра — с русскими
названиями (`name_ru`), типом по-русски (`kind_ru`), страной-контекстом и
упрощённой геометрией для подсветки.

Это мгновенные подсказки «по мере ввода». Всё остальное (мелкие города,
районы, адреса) ищется через OSM Nominatim по Enter — см. /geocode в server/app.py.

Использование:
    uv run python -m pipelines.build_search_index
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import geopandas as gpd
import pandas as pd
import typer
from shapely.geometry import mapping
from shapely.ops import linemerge, unary_union

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "natural_earth"
OUT_FILE = ROOT / "data" / "processed" / "search_places.geojson"

# Упрощение геометрии (градусы) — только для подсветки, не для анализа.
SIMPLIFY = {"country": 0.02, "admin1": 0.01, "region": 0.01, "marine": 0.02,
            "lake": 0.005, "river": 0.01}
COORD_DIGITS = 3

COUNTRY_KIND = {
    "Sovereign country": "страна", "Country": "страна", "Sovereignty": "страна",
    "Dependency": "зависимая территория", "Lease": "арендованная территория",
    "Disputed": "спорная территория", "Indeterminate": "территория",
}
# Регионы 1-го уровня: для России и соседей — по местному `type` (Oblast → область),
# иначе по `type_en` (первый вариант до «|»).
ADMIN1_LOCAL_KIND = {
    "Oblast": "область", "Voblast": "область", "Respublika": "республика", "Kray": "край",
    "Avtonomnyy Okrug": "автономный округ", "Avtonomnaya Oblast": "автономная область",
    "Gorod Federalnogo Znacheniya": "город федерального значения",
}
ADMIN1_KIND = {
    "province": "провинция", "district": "округ", "region": "регион", "state": "штат",
    "county": "графство / округ", "department": "департамент", "commune": "коммуна",
    "municipality": "муниципалитет", "prefecture": "префектура",
    "metropolitan department": "департамент", "statistical region": "статистический регион",
    "governorate": "мухафаза", "parish": "округ (приход)", "unitary authority": "унитарная единица",
    "autonomous community": "автономное сообщество", "canton": "кантон",
    "metropolitan borough": "район метрополии", "city": "город", "republic": "республика",
    "autonomous province": "автономная провинция", "territory": "территория",
    "voivodeship": "воеводство", "emirate": "эмират", "union territory": "союзная территория",
    "autonomous region": "автономный район", "federal district": "федеральный округ",
    "capital district": "столичный округ", "dependency": "зависимая территория", "atoll": "атолл",
}
CITY_KIND = {
    "Admin-0 capital":        "столица",
    "Admin-0 capital alt":    "столица",
    "Admin-0 region capital": "центр региона",
    "Admin-1 capital":        "центр региона",
    "Admin-1 region capital": "центр региона",
    "Populated place":        "город",
    "Populated Place":        "город",
    "Historic place":         "историческое место",
    "Scientific station":     "научная станция",
}
REGION_KIND = {
    "island": "остров", "range/mtn": "горы", "island group": "архипелаг",
    "plateau": "плато / нагорье", "desert": "пустыня", "pen/cape": "полуостров",
    "geoarea": "географическая область", "coast": "побережье", "plain": "равнина",
    "delta": "дельта", "peninsula": "полуостров", "basin": "котловина / бассейн",
    "continent": "континент", "valley": "долина", "lowland": "низменность",
    "tundra": "тундра", "isthmus": "перешеек", "wetlands": "болота",
    "gorge": "ущелье", "foothills": "предгорья", "lake": "озеро",
    "depression": "впадина", "cape": "мыс", "waterfall": "водопад", "pole": "полюс",
}
MARINE_KIND = {
    "sea": "море", "gulf": "залив", "bay": "залив", "strait": "пролив",
    "sound": "пролив", "channel": "пролив", "generic": "акватория",
    "lagoon": "лагуна", "fjord": "фьорд", "ocean": "океан", "river": "эстуарий",
    "reef": "риф", "inlet": "залив",
}
RIVER_KIND = {
    "River": "река", "Lake Centerline": "река", "River (Intermittent)": "пересыхающая река",
    "Canal": "канал",
}
LAKE_KIND = {"Lake": "озеро", "Reservoir": "водохранилище", "Alkaline Lake": "солёное озеро"}

app = typer.Typer(add_completion=False, help=__doc__)


def _read(name: str) -> gpd.GeoDataFrame:
    shp = next((RAW_DIR / name).glob("*.shp"))
    gdf = gpd.read_file(shp)
    gdf.columns = [c.lower() if c != "geometry" else c for c in gdf.columns]
    return gdf.set_geometry("geometry")


def _str(v) -> str | None:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return None
    s = str(v).strip()
    return s or None


def _round_coords(obj):
    if isinstance(obj, float):
        return round(obj, COORD_DIGITS)
    if isinstance(obj, (list, tuple)):
        return [_round_coords(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _round_coords(v) for k, v in obj.items()}
    return obj


def _bbox(geom) -> list[float]:
    """bbox [w, s, e, n]; для объектов через антимеридиан (Россия, Фиджи) — с e > 180,
    чтобы fitBounds показывал объект, а не весь мир."""
    w, s, e, n = geom.bounds
    if e - w > 180:
        parts = getattr(geom, "geoms", [geom])
        xs = []
        for p in parts:
            pw, _, pe, _ = p.bounds
            xs += [pw % 360, pe % 360 if pe % 360 else 360.0]
        w2, e2 = min(xs), max(xs)
        if e2 - w2 < e - w:
            w, e = w2, e2
            if w > 180:
                w, e = w - 360, e - 360
    return [round(w, 3), round(s, 3), round(e, 3), round(n, 3)]


def _center(geom) -> list[float]:
    """Точка «на объекте» для пина и старта линейки: середина реки, точка внутри полигона."""
    if geom.geom_type == "MultiLineString":
        geom = max(geom.geoms, key=lambda g: g.length)
    if geom.geom_type == "LineString":
        c = geom.interpolate(0.5, normalized=True)
    else:
        c = geom.representative_point()
    return [round(c.x, COORD_DIGITS), round(c.y, COORD_DIGITS)]


def _record(pid: str, kind_ru: str, name, name_ru, name_en, context, scalerank,
            geom, simplify: float | None, pop=None, extra_names=(), wikidata=None) -> dict | None:
    name, name_ru, name_en = _str(name), _str(name_ru), _str(name_en)
    if name and name.isupper():  # физ. области в NE подписаны капсом: «PLATEAU OF TIBET»
        name = name_en or name.title()
    if not (name or name_ru) or geom is None or geom.is_empty:
        return None
    bbox = _bbox(geom)
    center = _center(geom)
    if simplify:
        # Без preserve_topology мелкие острова схлопываются — в разы меньше файл;
        # если от объекта ничего не осталось (маленький остров), упрощаем бережно.
        simple = geom.simplify(simplify, preserve_topology=False)
        geom = simple if not simple.is_empty else geom.simplify(simplify, preserve_topology=True)
    try:
        sr = int(scalerank)
    except (TypeError, ValueError):
        sr = 10
    alt = sorted({n for n in (_str(x) for x in extra_names) if n} - {name, name_ru, name_en})
    props = {
        "id": pid, "kind_ru": kind_ru,
        "name": name, "name_ru": name_ru, "name_en": name_en, "alt_names": alt or None,
        "context": context, "scalerank": sr,
        "pop": int(pop) if pop and not math.isnan(pop) and pop > 0 else None,
        "bbox": bbox, "center": center, "wikidata": _str(wikidata),
    }
    return {
        "type": "Feature",
        "properties": {k: v for k, v in props.items() if v is not None},
        "geometry": _round_coords(mapping(geom)),
    }


def _country_lookup(countries: gpd.GeoDataFrame):
    """Страна (по-русски) для точки внутри объекта — контекст в выдаче («Волга · Россия»)."""
    sindex_gdf = countries[["name_ru", "geometry"]].reset_index(drop=True)

    def lookup(geom) -> str | None:
        pt = geom.representative_point()
        hits = sindex_gdf.iloc[list(sindex_gdf.sindex.query(pt, predicate="within"))]
        return _str(hits.iloc[0]["name_ru"]) if len(hits) else None
    return lookup


@app.command()
def main() -> None:
    if not RAW_DIR.exists():
        raise typer.Exit("Нет data/raw/natural_earth — сначала pipelines.download_natural_earth")

    countries = _read("countries")
    a3_to_ru = dict(zip(countries["adm0_a3"], countries["name_ru"], strict=True))
    country_of = _country_lookup(countries)
    feats: list[dict | None] = []

    for i, r in countries.iterrows():
        kind = COUNTRY_KIND.get(r["type"], "территория")
        feats.append(_record(f"ne_country_{i}", kind, r["name"], r["name_ru"], r["name_en"],
                             None, r["scalerank"] - 3, r.geometry, SIMPLIFY["country"],
                             extra_names=[r["name_long"], r["admin"], r["formal_en"]],
                             wikidata=r.get("wikidataid")))

    for i, r in _read("admin1").iterrows():
        type_en = (_str(r["type_en"]) or "").split("|")[0].strip().lower()
        kind = ADMIN1_LOCAL_KIND.get(_str(r["type"])) or ADMIN1_KIND.get(type_en, "регион")
        country = _str(a3_to_ru.get(r["adm0_a3"])) or _str(r["admin"])
        alt = [*(_str(r["name_alt"]) or "").split("|"),
               r["name_local"], r["woe_name"], r["gn_name"]]
        feats.append(_record(f"ne_admin1_{i}", kind, r["name"], r["name_ru"], r["name_en"],
                             country, r["scalerank"], r.geometry, SIMPLIFY["admin1"],
                             extra_names=alt, wikidata=r.get("wikidataid")))

    for i, r in _read("populated").iterrows():
        country = _str(a3_to_ru.get(r["adm0_a3"])) or _str(r["adm0name"])
        ctx = ", ".join(x for x in (_str(r["adm1name"]), country) if x)
        feats.append(_record(f"ne_city_{i}", CITY_KIND.get(r["featurecla"], "населённый пункт"),
                             r["name"], r["name_ru"], r["name_en"], ctx or None, r["scalerank"],
                             r.geometry, None, pop=r["pop_max"], extra_names=[r["nameascii"]],
                             wikidata=r.get("wikidataid")))

    for i, r in _read("regions_polys").iterrows():
        cla = str(r["featurecla"]).lower()
        if cla == "dragons-be-here":
            continue
        feats.append(_record(f"ne_region_{i}", REGION_KIND.get(cla, cla), r["name"], r["name_ru"],
                             r["name_en"], country_of(r.geometry), r["scalerank"], r.geometry,
                             SIMPLIFY["region"], extra_names=[r["namealt"]],
                             wikidata=r.get("wikidataid")))

    for i, r in _read("regions_points").iterrows():
        cla = str(r["featurecla"]).lower()
        feats.append(_record(f"ne_point_{i}", REGION_KIND.get(cla, cla), r["name"], r["name_ru"],
                             r["name_en"], country_of(r.geometry), r["scalerank"], r.geometry,
                             None, extra_names=[r["name_alt"]], wikidata=r.get("wikidataid")))

    for i, r in _read("marine_polys").iterrows():
        cla = str(r["featurecla"]).lower()
        feats.append(_record(f"ne_marine_{i}", MARINE_KIND.get(cla, cla), r["name"], r["name_ru"],
                             r["name_en"], None, r["scalerank"], r.geometry, SIMPLIFY["marine"],
                             extra_names=[r["namealt"]], wikidata=r.get("wikidataid")))

    for i, r in _read("lakes").iterrows():
        feats.append(_record(f"ne_lake_{i}", LAKE_KIND.get(r["featurecla"], "озеро"), r["name"],
                             r["name_ru"], r["name_en"], country_of(r.geometry), r["scalerank"],
                             r.geometry, SIMPLIFY["lake"], extra_names=[r["name_alt"]],
                             wikidata=r.get("wikidataid")))

    # Реки в NE порезаны на сегменты — склеиваем по (name, rivernum) в одну линию.
    rivers = _read("rivers")
    rivers = rivers[rivers["name"].notna()]
    for i, ((name, _num), grp) in enumerate(rivers.groupby(["name", "rivernum"], dropna=False)):
        geom = unary_union(list(grp.geometry))
        if geom.geom_type == "MultiLineString":
            geom = linemerge(geom)
        first = grp.sort_values("scalerank").iloc[0]
        feats.append(_record(f"ne_river_{i}", RIVER_KIND.get(first["featurecla"], "река"), name,
                             first["name_ru"], first["name_en"], country_of(geom),
                             grp["scalerank"].min(), geom, SIMPLIFY["river"],
                             extra_names=[first["name_alt"]], wikidata=first.get("wikidataid")))

    out = [f for f in feats if f]
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    OUT_FILE.write_text(json.dumps(
        {"type": "FeatureCollection", "name": "search_places",
         "description": "Natural Earth 10m — страны, города, физ. области, моря, реки, озёра",
         "features": out},
        ensure_ascii=False, separators=(",", ":")))
    kinds = pd.Series([f["properties"]["kind_ru"] for f in out]).value_counts()
    typer.echo(f"✓ {OUT_FILE.relative_to(ROOT)}: {len(out)} объектов, "
               f"{OUT_FILE.stat().st_size / 1e6:.1f} MB")
    typer.echo(kinds.head(15).to_string())


if __name__ == "__main__":
    app()
