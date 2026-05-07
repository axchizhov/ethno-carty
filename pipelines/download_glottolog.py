"""Glottolog — точки языков (только Points; полигоны не пробуются).

Glottolog (Hammarström, Forkel, Haspelmath et al.) — глобальный
лингвистический каталог: ~27 тыс. языков/семей/диалектов с координатами.
Лицензия CC-BY 4.0.

Glottolog НЕ публикует полигоны ареалов; только точки на каждый язык.
Раньше мы пробовали convex-hull по точкам семьи, но для больших
рассыпанных семей (пиджины, индоевропейские после колониальной
экспансии) он давал кашу. Теперь оставляем ТОЛЬКО точки.

Производит: data/processed/glottolog_languages.geojson — Point
FeatureCollection (~8000 языков) с language_name, family_id,
family_name, macroarea, is_isolate.

Использование:
    uv run python -m pipelines.download_glottolog
"""
from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

import httpx
import typer

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "glottolog"
LANGUAGES_OUT = ROOT / "data" / "processed" / "glottolog_languages.geojson"

URL = "https://raw.githubusercontent.com/glottolog/glottolog-cldf/master/cldf/languages.csv"

app = typer.Typer(add_completion=False, help=__doc__)


def _download(url: str, dst: Path) -> None:
    if dst.exists() and dst.stat().st_size > 1_000_000:
        typer.echo(f"  • кэш: {dst.name} ({dst.stat().st_size / 1e6:.1f} МБ)")
        return
    typer.echo(f"  • качаю {url}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with httpx.stream("GET", url, follow_redirects=True, timeout=120.0) as r:
        r.raise_for_status()
        with dst.open("wb") as f:
            for chunk in r.iter_bytes(chunk_size=1 << 16):
                f.write(chunk)


@app.command()
def main() -> None:
    raw = RAW_DIR / "languages.csv"
    _download(URL, raw)

    # Сначала строим mapping languoid_id → name (для семей)
    languoid_name: dict[str, str] = {}
    rows: list[dict] = []
    with raw.open(encoding="utf-8") as f:
        for row in csv.DictReader(f):
            languoid_name[row["ID"]] = row.get("Name", row["ID"])
            rows.append(row)

    lang_features = []
    for row in rows:
        if row.get("Level") != "language":
            continue
        try:
            lat = float(row["Latitude"])
            lon = float(row["Longitude"])
        except (ValueError, TypeError):
            continue
        fam = row.get("Family_ID") or row["ID"]
        fam_name = languoid_name.get(fam, fam)
        lang_features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [lon, lat]},
            "properties": {
                "languoid_id": row["ID"],
                "language_name": row.get("Name") or row["ID"],
                "family_id": fam,
                "family_name": fam_name,
                "macroarea": row.get("Macroarea"),
                "iso": row.get("ISO639P3code"),
                "is_isolate": (row.get("Is_Isolate") or "").lower() == "true",
                "data_source": "academic",
                "source_short": "Glottolog (Hammarström, Forkel, Haspelmath, CC-BY 4.0)",
            },
        })
    LANGUAGES_OUT.parent.mkdir(parents=True, exist_ok=True)
    LANGUAGES_OUT.write_text(
        json.dumps({"type": "FeatureCollection", "features": lang_features}, ensure_ascii=False)
    )
    typer.echo(f"  ✓ {LANGUAGES_OUT.relative_to(ROOT)}  ({len(lang_features)} точек языков)")


if __name__ == "__main__":
    app()
