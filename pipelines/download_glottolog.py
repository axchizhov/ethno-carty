"""Glottolog языковые семьи как полигоны через convex-hull.

Glottolog (Hammarström, Forkel, Haspelmath et al.) — глобальный
лингвистический каталог: ~27 тыс. языков/семей/диалектов с координатами.
Лицензия CC-BY 4.0.

Семьи как полигоны Glottolog не публикует — у каждого языка только
точечные координаты. Мы вычисляем convex-hull для каждой семьи,
содержащей ≥3 языка. Это даёт ~150 полигонов покрывающих ареалы
крупных лингвистических семей (Indo-European, Sino-Tibetan, Bantu и т. д.).

Производит: data/processed/glottolog_families.geojson — Polygon
FeatureCollection с family_id, family_name, n_languages.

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
PROCESSED = ROOT / "data" / "processed" / "glottolog_families.geojson"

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


def _convex_hull(points: list[tuple[float, float]]) -> list[tuple[float, float]] | None:
    """Andrew monotone chain. Возвращает CCW-полигон или None если <3 точек."""
    pts = sorted(set(points))
    if len(pts) < 3:
        return None

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1] + [lower[0]]  # замыкаем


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

    # Группируем точки языков (Level == language) по Family_ID
    points_by_family: dict[str, list[tuple[float, float]]] = defaultdict(list)
    for row in rows:
        if row.get("Level") != "language":
            continue
        fam = row.get("Family_ID") or ""
        if not fam:
            # Изолят — это сам по себе семья (берём ID языка как family).
            fam = row["ID"]
        try:
            lat = float(row["Latitude"])
            lon = float(row["Longitude"])
        except (ValueError, TypeError):
            continue
        points_by_family[fam].append((lon, lat))

    typer.echo(f"  • уникальных семей: {len(points_by_family)}")
    typer.echo(f"  • с ≥3 языками:    {sum(1 for v in points_by_family.values() if len(v) >= 3)}")

    features = []
    for fam_id, pts in points_by_family.items():
        if len(pts) < 3:
            continue
        hull = _convex_hull(pts)
        if not hull:
            continue
        fam_name = languoid_name.get(fam_id, fam_id)
        features.append({
            "type": "Feature",
            "geometry": {"type": "Polygon", "coordinates": [[[x, y] for x, y in hull]]},
            "properties": {
                "family_id": fam_id,
                "family_name": fam_name,
                "n_languages": len(pts),
                "data_source": "academic",
                "source_short": "Glottolog (Hammarström, Forkel, Haspelmath, CC-BY 4.0)",
            },
        })

    PROCESSED.parent.mkdir(parents=True, exist_ok=True)
    PROCESSED.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False)
    )
    typer.echo(f"  ✓ {PROCESSED.relative_to(ROOT)}  ({PROCESSED.stat().st_size / 1e6:.1f} МБ, {len(features)} полигонов)")


if __name__ == "__main__":
    app()
