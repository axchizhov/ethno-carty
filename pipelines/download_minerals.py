"""USGS MRDS — глобальные месторождения полезных ископаемых.

Источник: https://mrdata.usgs.gov/mrds/ (Mineral Resources Data System).
File: https://mrdata.usgs.gov/mrds/mrds-csv.zip (~50 МБ CSV, public domain).

База содержит ~300 тыс. записей. Мы фильтруем по основным commodity
(commod1, commod2, commod3) и группируем в 4 категории:
- ferrous (чёрные металлы): Fe, Mn, Cr, V, Ni, Co, Ti
- nonferrous (цветные): Cu, Sn, Zn, Pb, Al, Sb, Bi, Mo, W
- precious (драгоценные): Au, Ag, Pt, Pd, U, REE
- nonmetal (неметаллы): S, Salt, P (фосфор), C (уголь), асбест и т. д.

Каждая запись получает category, era_label="modern" (для контекста — это
современные данные о геологии, не древние шахты), data_source=academic.

Использование:
    uv run python -m pipelines.download_minerals
"""
from __future__ import annotations

import csv
import io
import json
import zipfile
from pathlib import Path

import httpx
import typer

from pipelines.bbox import BBOX

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "minerals"
PROCESSED = ROOT / "data" / "processed" / "minerals.geojson"

URL = "https://mrdata.usgs.gov/mrds/mrds-csv.zip"

# MRDS использует ПОЛНЫЕ английские имена commodity (Gold, Copper, Iron…).
# Классифицируем по substring-совпадению — порядок важен (precious проверяем
# раньше nonferrous, потому что "Lead, Silver" должен попасть в precious).
GROUP_KEYWORDS: list[tuple[str, list[str]]] = [
    ("precious",   ["Gold", "Silver", "Platinum", "Palladium", "Uranium", "Thorium",
                    "Diamond", "Rare Earth", "Gemstone"]),
    ("ferrous",    ["Iron", "Manganese", "Chromium", "Vanadium", "Nickel", "Cobalt",
                    "Titanium"]),
    ("nonferrous", ["Copper", "Tin", "Zinc", "Lead", "Aluminum", "Aluminium",
                    "Antimony", "Bismuth", "Molybdenum", "Tungsten", "Mercury",
                    "Arsenic"]),
    ("nonmetal",   ["Sulfur", "Phosphate", "Coal", "Salt", "Asbestos", "Mica", "Talc",
                    "Fluor", "Barit", "Limestone", "Stone", "Sand", "Gravel", "Clay",
                    "Gypsum", "Borate", "Potash", "Halite"]),
]

GROUP_LABELS_RU = {
    "ferrous":    "чёрные металлы",
    "nonferrous": "цветные металлы",
    "precious":   "драгоценные / радиоактивные",
    "nonmetal":   "неметаллы",
}

app = typer.Typer(add_completion=False, help=__doc__)


def _download(url: str, dst: Path) -> None:
    if dst.exists() and dst.stat().st_size > 1_000_000:
        typer.echo(f"  • кэш: {dst.name} ({dst.stat().st_size / 1e6:.1f} МБ)")
        return
    typer.echo(f"  • качаю {url} → {dst}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with httpx.stream("GET", url, follow_redirects=True, timeout=600.0) as r:
        r.raise_for_status()
        total = int(r.headers.get("content-length", 0))
        done = 0
        with dst.open("wb") as f:
            for chunk in r.iter_bytes(chunk_size=1 << 20):
                f.write(chunk)
                done += len(chunk)
                if total:
                    pct = 100 * done / total
                    typer.echo(f"\r    {pct:5.1f}% ({done / 1e6:.0f} МБ)", nl=False)
        typer.echo("")


def _classify(commodities_str: str) -> str | None:
    """Substring-классификация по полным commodity-именам MRDS."""
    s = commodities_str.lower()
    for group, keywords in GROUP_KEYWORDS:
        for kw in keywords:
            if kw.lower() in s:
                return group
    return None


@app.command()
def main() -> None:
    PROCESSED.parent.mkdir(parents=True, exist_ok=True)
    zip_path = RAW_DIR / "mrds-csv.zip"
    _download(URL, zip_path)

    typer.echo("  • парсинг CSV из ZIP…")
    with zipfile.ZipFile(zip_path) as z:
        # В архиве должен быть mrds.csv или похожее
        names = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if not names:
            raise RuntimeError(f"CSV не найден в {zip_path}: {z.namelist()}")
        csv_name = names[0]
        typer.echo(f"  • читаю {csv_name}")
        with z.open(csv_name) as f:
            text = io.TextIOWrapper(f, encoding="utf-8", errors="replace")
            reader = csv.DictReader(text)
            features = []
            counts = {"ferrous": 0, "nonferrous": 0, "precious": 0, "nonmetal": 0}
            seen = 0
            for row in reader:
                seen += 1
                try:
                    lon = float(row.get("longitude") or row.get("Longitude") or "")
                    lat = float(row.get("latitude") or row.get("Latitude") or "")
                except (ValueError, TypeError):
                    continue
                if not (BBOX.west <= lon <= BBOX.east and BBOX.south <= lat <= BBOX.north):
                    continue
                # Объединённая строка commodity из commod1,commod2,commod3
                parts = [row.get(k) or "" for k in ("commod1", "commod2", "commod3")]
                commods_str = "; ".join(p for p in parts if p)
                cat = _classify(commods_str)
                if cat is None:
                    continue
                # Только подтверждённые месторождения и заводы — отсекаем
                # Occurrence/Prospect/Unknown (~120k записей).
                if (row.get("dev_stat") or "") not in {"Producer", "Past Producer", "Plant"}:
                    continue
                counts[cat] += 1
                features.append({
                    "type": "Feature",
                    "geometry": {"type": "Point", "coordinates": [lon, lat]},
                    "properties": {
                        "category": cat,
                        "category_ru": GROUP_LABELS_RU[cat],
                        "name": row.get("site_name") or row.get("name") or "",
                        "commodities": commods_str,
                        "country": row.get("country") or "",
                        "state": row.get("state") or "",
                        "dev_stat": row.get("dev_stat") or "",
                        "data_source": "academic",
                        "source_short": "USGS MRDS",
                    },
                })
    typer.echo(f"  • просмотрено: {seen}")
    typer.echo(f"  • отобрано:    {len(features)}  ferrous={counts['ferrous']}  nonferrous={counts['nonferrous']}  precious={counts['precious']}  nonmetal={counts['nonmetal']}")
    PROCESSED.write_text(json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False))
    typer.echo(f"  ✓ {PROCESSED.relative_to(ROOT)}  ({PROCESSED.stat().st_size / 1e6:.1f} МБ)")


if __name__ == "__main__":
    app()
