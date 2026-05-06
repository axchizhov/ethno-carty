"""Сборка PMTiles vector tileset из CSV/GeoJSON каталога.

Берёт catalog/settlements/*.csv и catalog/cultures/*.geojson, конвертирует в
один общий PMTiles с двумя слоями: settlements и cultures. Каждый объект
сохраняет era_id для фильтрации в MapLibre.

Требует: tippecanoe (brew install tippecanoe).

Использование:
    uv run python -m pipelines.build_pmtiles_vectors
"""
from __future__ import annotations

import csv
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import typer
from shapely.geometry import Point, shape

from pipelines._arrows import linestring_to_arrows

ROOT = Path(__file__).resolve().parents[1]
SETTLEMENTS_DIR = ROOT / "catalog" / "settlements"
CULTURES_DIR = ROOT / "catalog" / "cultures"
NOMADIC_DIR = ROOT / "catalog" / "nomadic"
MARITIME_DIR = ROOT / "catalog" / "maritime"
REGIONS_FILE = ROOT / "catalog" / "regions.geojson"
GEOGRAPHY_FILE = ROOT / "data" / "processed" / "geography.geojson"
OSM_HISTORIC_FILE = ROOT / "catalog" / "raw" / "osm_historic.geojson"
PMTILES_DIR = ROOT / "data" / "pmtiles"
OSM_RELEVANT_TAGS = {"archaeological_site", "fort"}


def _load_regions() -> list[tuple[str, "shape"]]:
    """Список (region_id, shapely-геометрия) для PIP-тестов."""
    if not REGIONS_FILE.exists():
        return []
    data = json.loads(REGIONS_FILE.read_text())
    out = []
    for feat in data.get("features", []):
        rid = feat["properties"].get("region_id")
        if rid:
            out.append((rid, shape(feat["geometry"])))
    return out


def _region_at(lon: float, lat: float, regions: list) -> str:
    p = Point(lon, lat)
    for rid, geom in regions:
        if geom.contains(p) or geom.touches(p):
            return rid
    return ""

app = typer.Typer(add_completion=False, help=__doc__)


def _settlements_to_geojson(out_path: Path, regions: list) -> int:
    features = []
    for csv_path in sorted(SETTLEMENTS_DIR.glob("*.csv")):
        # era_id выводится из имени файла: era_B_rus_8_10c.csv → era_b
        era_id = _era_id_from_filename(csv_path.stem)
        with csv_path.open(encoding="utf-8") as f:
            for row in csv.DictReader(f):
                try:
                    lon = float(row["lon"])
                    lat = float(row["lat"])
                except (KeyError, ValueError):
                    continue
                props = {
                    **row,
                    "era_id": era_id,
                    "region_id": _region_at(lon, lat, regions),
                }
                # числа в свойствах
                for k in ("date_start", "date_end", "pop_estimate"):
                    if props.get(k):
                        try:
                            props[k] = float(props[k])
                        except ValueError:
                            pass
                features.append(
                    {
                        "type": "Feature",
                        "geometry": {"type": "Point", "coordinates": [lon, lat]},
                        "properties": props,
                    }
                )
    out_path.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False)
    )
    return len(features)


def _cultures_to_geojson(out_path: Path) -> int:
    features = []
    for gj_path in sorted(CULTURES_DIR.glob("*.geojson")):
        era_id = _era_id_from_filename(gj_path.stem)
        data = json.loads(gj_path.read_text())
        for feat in data.get("features", []):
            feat.setdefault("properties", {})["era_id"] = era_id
            features.append(feat)
    out_path.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False)
    )
    return len(features)


def _geography_with_arrows(out_path: Path) -> int:
    """Копирует geography.geojson и добавляет треугольники-стрелки для крупных рек.

    Стрелки добавляются как отдельные features с geo_type='river_arrow_tri'
    и feature_kind='arrow', чтобы стилизовать их как fill (не зависим
    от шрифта demotiles, у которого нет глифов U+2192/U+25B6).
    """
    if not GEOGRAPHY_FILE.exists():
        out_path.write_text(json.dumps({"type": "FeatureCollection", "features": []}))
        return 0
    data = json.loads(GEOGRAPHY_FILE.read_text())
    feats = list(data.get("features", []))
    river_count = 0
    for f in list(feats):
        p = f.get("properties", {}) or {}
        if p.get("geo_type") != "river":
            continue
        try:
            sr = int(p.get("scalerank", 99))
        except (TypeError, ValueError):
            sr = 99
        if sr > 5:
            continue
        # Шаг ~3° по долготе/широте, размер ~0.45° — хорошо видно на zoom 3-6.
        feats.extend(linestring_to_arrows(
            f.get("geometry"),
            interval_deg=3.0,
            size_deg=0.45,
            inherit_props={
                "geo_type": "river_arrow_tri",
                "name": p.get("name", ""),
                "scalerank": sr,
            },
        ))
        river_count += 1
    out_path.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False))
    typer.echo(f"  • river-arrows:  стрелки для {river_count} крупных рек")
    return len(feats)


def _osm_historic_filtered(out_path: Path) -> int:
    """Фильтрует raw OSM по релевантным тегам (archaeological_site, fort)."""
    if not OSM_HISTORIC_FILE.exists():
        out_path.write_text(json.dumps({"type": "FeatureCollection", "features": []}, ensure_ascii=False))
        return 0
    data = json.loads(OSM_HISTORIC_FILE.read_text())
    feats = []
    for f in data.get("features", []):
        p = f.get("properties", {})
        if p.get("historic") in OSM_RELEVANT_TAGS:
            feats.append(f)
    out_path.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False))
    return len(feats)


def _nomadic_to_geojson(out_path: Path) -> int:
    features = []
    if not NOMADIC_DIR.exists():
        out_path.write_text(
            json.dumps({"type": "FeatureCollection", "features": []}, ensure_ascii=False)
        )
        return 0
    for gj_path in sorted(NOMADIC_DIR.glob("*.geojson")):
        era_id = _era_id_from_filename(gj_path.stem)
        data = json.loads(gj_path.read_text())
        for feat in data.get("features", []):
            props = feat.setdefault("properties", {})
            props["era_id"] = era_id
            features.append(feat)
            # Стрелки направления — только для directional_route
            if props.get("nomadic_layer") == "directional_route":
                inherit = {
                    "era_id": era_id,
                    "nomadic_layer": "directional_route",
                    "culture_id": props.get("culture_id"),
                    "name_ru": props.get("name_ru"),
                    "date_start": props.get("date_start"),
                    "date_end": props.get("date_end"),
                }
                features.extend(linestring_to_arrows(
                    feat.get("geometry"),
                    interval_deg=2.5,
                    size_deg=0.5,
                    inherit_props=inherit,
                ))
    out_path.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False)
    )
    return len(features)


def _maritime_to_geojson(out_path: Path) -> int:
    features = []
    if not MARITIME_DIR.exists():
        out_path.write_text(
            json.dumps({"type": "FeatureCollection", "features": []}, ensure_ascii=False)
        )
        return 0
    for gj_path in sorted(MARITIME_DIR.glob("*.geojson")):
        era_id = _era_id_from_filename(gj_path.stem)
        data = json.loads(gj_path.read_text())
        for feat in data.get("features", []):
            props = feat.setdefault("properties", {})
            props["era_id"] = era_id
            features.append(feat)
            inherit = {
                "era_id": era_id,
                "maritime_layer": props.get("maritime_layer"),
                "route_id": props.get("route_id"),
                "name_ru": props.get("name_ru"),
                "date_start": props.get("date_start"),
                "date_end": props.get("date_end"),
            }
            features.extend(linestring_to_arrows(
                feat.get("geometry"),
                interval_deg=6.0,
                size_deg=0.8,
                inherit_props=inherit,
            ))
    out_path.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False)
    )
    return len(features)


def _era_id_from_filename(stem: str) -> str:
    # era_B_rus_8_10c → era_b
    # era_A_slavic_5_7c → era_a
    # prehistoric → prehistoric (несколько эпох; era_id берётся из properties)
    parts = stem.lower().split("_")
    if len(parts) >= 2 and parts[0] == "era":
        return f"era_{parts[1]}"
    return stem.lower()


def _run_tippecanoe(
    settlements_gj: Path, cultures_gj: Path, nomadic_gj: Path, maritime_gj: Path,
    regions_gj: Path, geography_gj: Path, osm_gj: Path, out_pmtiles: Path
) -> None:
    if shutil.which("tippecanoe") is None:
        raise RuntimeError("tippecanoe не найден. Установи: brew install tippecanoe")
    if out_pmtiles.exists():
        out_pmtiles.unlink()
    cmd = [
        "tippecanoe",
        "-o", str(out_pmtiles),
        "--minimum-zoom", "1",
        "--maximum-zoom", "10",
        "-r1",
        "--no-feature-limit",
        "--no-tile-size-limit",
        "-L", json.dumps({"file": str(settlements_gj), "layer": "settlements"}),
        "-L", json.dumps({"file": str(cultures_gj), "layer": "cultures"}),
        "-L", json.dumps({"file": str(nomadic_gj), "layer": "nomadic"}),
        "-L", json.dumps({"file": str(maritime_gj), "layer": "maritime"}),
        "-L", json.dumps({"file": str(regions_gj), "layer": "regions"}),
        "-L", json.dumps({"file": str(geography_gj), "layer": "geography"}),
        "-L", json.dumps({"file": str(osm_gj), "layer": "osm_historic"}),
    ]
    subprocess.run(cmd, check=True)


@app.command()
def main() -> None:
    PMTILES_DIR.mkdir(parents=True, exist_ok=True)
    regions = _load_regions()
    typer.echo(f"  • regions:     {len(regions)} макрозон")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        s_gj = tmp_path / "settlements.geojson"
        c_gj = tmp_path / "cultures.geojson"
        n_gj = tmp_path / "nomadic.geojson"
        m_gj = tmp_path / "maritime.geojson"
        r_gj = tmp_path / "regions.geojson"
        g_gj = tmp_path / "geography.geojson"
        o_gj = tmp_path / "osm_historic.geojson"
        n_s = _settlements_to_geojson(s_gj, regions)
        n_c = _cultures_to_geojson(c_gj)
        n_n = _nomadic_to_geojson(n_gj)
        n_m = _maritime_to_geojson(m_gj)
        if REGIONS_FILE.exists():
            shutil.copy(REGIONS_FILE, r_gj)
        else:
            r_gj.write_text(json.dumps({"type": "FeatureCollection", "features": []}))
        n_g = _geography_with_arrows(g_gj)
        n_o = _osm_historic_filtered(o_gj)
        typer.echo(f"  • settlements:  {n_s} точек")
        typer.echo(f"  • cultures:     {n_c} полигонов")
        typer.echo(f"  • nomadic:      {n_n} объектов")
        typer.echo(f"  • maritime:     {n_m} морских путей")
        typer.echo(f"  • geography:    {n_g} объектов (Natural Earth)")
        typer.echo(f"  • osm_historic: {n_o} объектов (archaeological_site + fort)")
        out = PMTILES_DIR / "vectors.pmtiles"
        _run_tippecanoe(s_gj, c_gj, n_gj, m_gj, r_gj, g_gj, o_gj, out)
        typer.echo(f"  ✓ {out.relative_to(ROOT)}  ({out.stat().st_size / 1e6:.2f} МБ)")


if __name__ == "__main__":
    app()
