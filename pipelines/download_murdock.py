"""Murdock Ethnographic Atlas (1967) через D-PLACE — точки 1291 общества.

Источник: D-PLACE (Database of Places, Language, Culture, Environment),
   https://github.com/D-PLACE/dplace-data — `datasets/EA/societies.csv`.
Лицензия: CC0 / public domain.

Каждое общество — точка с координатами и набором метаданных.
Murdock-регион зашифрован в первой букве `id` (например `Aa1` → Africa):
  A — Africa
  C — Circum-Mediterranean
  E — East Eurasia
  I — Insular Pacific
  N — North America
  S — South & Central America

Более детальная подгруппировка (Aa, Ab, Ac, …) в Atlas обозначает
кластеры близких обществ.

Производит: data/processed/murdock.geojson — Point-FeatureCollection
с name, region_letter, region_label, subregion_code, glottocode,
focal_year, hraf_link.

Использование:
    uv run python -m pipelines.download_murdock
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import httpx
import typer

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "murdock"
PROCESSED = ROOT / "data" / "processed" / "murdock.geojson"

URL = "https://raw.githubusercontent.com/D-PLACE/dplace-data/master/datasets/EA/societies.csv"

REGION_LABELS = {
    "A": "Africa (Африка)",
    "C": "Circum-Mediterranean (Средиземноморье и Бл. Восток)",
    "E": "East Eurasia (Евразия)",
    "I": "Insular Pacific (Острова Тихого океана)",
    "N": "North America (Сев. Америка)",
    "S": "South & Central America (Юж. и Цент. Америка)",
}

app = typer.Typer(add_completion=False, help=__doc__)


def _download(url: str, dst: Path) -> None:
    if dst.exists() and dst.stat().st_size > 50_000:
        typer.echo(f"  • кэш: {dst.name} ({dst.stat().st_size / 1e3:.0f} КБ)")
        return
    typer.echo(f"  • качаю {url}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with httpx.stream("GET", url, follow_redirects=True, timeout=60.0) as r:
        r.raise_for_status()
        with dst.open("wb") as f:
            for chunk in r.iter_bytes(chunk_size=1 << 16):
                f.write(chunk)


@app.command()
def main() -> None:
    raw = RAW_DIR / "societies.csv"
    _download(URL, raw)
    features = []
    region_counts: dict[str, int] = {}
    with raw.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                lat = float(row["Lat"])
                lon = float(row["Long"])
            except (ValueError, TypeError):
                continue
            soc_id = row["id"]  # 'Aa1', 'Cc23', etc.
            region_letter = soc_id[0]
            subregion_code = soc_id[:2]
            region_counts[region_letter] = region_counts.get(region_letter, 0) + 1
            features.append({
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [lon, lat]},
                "properties": {
                    "society_id": soc_id,
                    "name": row.get("pref_name_for_society"),
                    "alt_names": row.get("alt_names_by_society"),
                    "region_letter": region_letter,
                    "region_label": REGION_LABELS.get(region_letter, region_letter),
                    "subregion_code": subregion_code,
                    "glottocode": row.get("glottocode"),
                    "focal_year": row.get("main_focal_year"),
                    "hraf_link": row.get("HRAF_link"),
                    "data_source": "academic",
                    "source_short": "Murdock 1967, Ethnographic Atlas (via D-PLACE, CC0)",
                },
            })
    typer.echo(f"  • обществ: {len(features)}")
    typer.echo(f"  • по регионам: {sorted(region_counts.items())}")
    PROCESSED.parent.mkdir(parents=True, exist_ok=True)
    PROCESSED.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False)
    )
    typer.echo(f"  ✓ {PROCESSED.relative_to(ROOT)}  ({PROCESSED.stat().st_size / 1e3:.0f} КБ)")


if __name__ == "__main__":
    app()
