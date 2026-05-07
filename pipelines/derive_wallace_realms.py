"""Биогеографические царства Wallace (8 realms по Olson 2001) из RESOLVE.

Восемь биогеографических царств — классическая Wallace-классификация
обновлённая Olson et al. 2001: Palearctic, Nearctic, Afrotropic,
Indomalayan, Oceanian, Australasian, Neotropic, Antarctic. Holt et al.
2013 предложили 11-зональное обновление, но 8-зональная версия
встроена в RESOLVE Ecoregions 2017 (поле REALM) — её используем
как канон.

Алгоритм: dissolve (union) полигонов RESOLVE-экорегионов по REALM-полю.

Источник базы: data/processed/biomes.geojson (созданный
download_biomes_wwf.py).
Производит: data/processed/wallace_realms.geojson — 8 полигонов
с realm_code, realm_name (рус.).

Использование:
    uv run python -m pipelines.derive_wallace_realms
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

import typer
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "processed" / "biomes.geojson"
DST = ROOT / "data" / "processed" / "wallace_realms.geojson"

REALM_NAMES_RU = {
    "Palearctic":   "Палеарктика (Евразия + Сев. Африка)",
    "Nearctic":     "Неарктика (Северная Америка)",
    "Afrotropic":   "Афротропика (Африка южнее Сахары)",
    "Indomalay":    "Индомалайская (Юж. + ЮВ Азия)",
    "Indomalayan":  "Индомалайская (Юж. + ЮВ Азия)",
    "Oceania":      "Океания (Полинезия, Микронезия)",
    "Oceanian":     "Океания (Полинезия, Микронезия)",
    "Australasia":  "Австралазия (Австралия + Н. Зеландия)",
    "Australasian": "Австралазия (Австралия + Н. Зеландия)",
    "Neotropic":    "Неотропика (Юж. + Цент. Америка)",
    "Neotropical":  "Неотропика (Юж. + Цент. Америка)",
    "Antarctic":    "Антарктика",
    "N/A":          "(не определено)",
}

app = typer.Typer(add_completion=False, help=__doc__)


@app.command()
def main() -> None:
    if not SRC.exists():
        raise typer.BadParameter(f"{SRC} не найден; запусти download_biomes_wwf")
    typer.echo(f"  • читаю {SRC.relative_to(ROOT)}")
    data = json.loads(SRC.read_text())
    by_realm: dict[str, list] = defaultdict(list)
    for f in data.get("features", []):
        realm = (f.get("properties") or {}).get("REALM") or "N/A"
        by_realm[realm].append(shape(f["geometry"]))
    typer.echo(f"  • царств: {len(by_realm)}")

    features = []
    for realm, geoms in by_realm.items():
        merged = unary_union(geoms)
        # Упрощаем для уменьшения объёма (5 km tolerance)
        merged = merged.simplify(0.05, preserve_topology=True)
        n = len(geoms)
        features.append({
            "type": "Feature",
            "geometry": mapping(merged),
            "properties": {
                "realm_code": realm,
                "realm_name": REALM_NAMES_RU.get(realm, realm),
                "n_ecoregions": n,
                "data_source": "academic",
                "source_short": "Wallace 1876 / Olson et al. 2001 (через RESOLVE Ecoregions 2017, CC-BY 4.0)",
            },
        })
        typer.echo(f"    - {realm}: {n} экорегионов → {merged.geom_type}")

    DST.parent.mkdir(parents=True, exist_ok=True)
    DST.write_text(json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False))
    typer.echo(f"  ✓ {DST.relative_to(ROOT)}  ({DST.stat().st_size / 1e6:.1f} МБ, {len(features)} полигонов)")


if __name__ == "__main__":
    app()
