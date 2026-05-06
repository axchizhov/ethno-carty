"""GeoEPR 2021 — современные политически значимые этнические группы.

Источник: ETH Zürich, Cederman et al., GROW^up portal.
   https://icr.ethz.ch/data/epr/geoepr/
   https://growup.ethz.ch/
Дата: 2021 (последний релиз).
~600 этнических групп с полигонами и статусом EPR. Лицензия CC-BY-NC.
~27 МБ GeoJSON.

EPR-статус (Ethnic Power Relations):
  monopoly    — единолично контролирует государство
  dominant    — доминирующая (но не монопольная)
  senior      — старший партнёр коалиции
  junior      — младший партнёр
  powerless   — без доступа к политической власти
  discriminated — активно дискриминируемая
  state collapse / irrelevant — иные

Производит:
  data/processed/geoepr.geojson — упрощённая, с обогащением метадаты.

Использование:
    uv run python -m pipelines.download_geoepr
"""
from __future__ import annotations

import json
from pathlib import Path

import httpx
import typer

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "geoepr"
PROCESSED = ROOT / "data" / "processed" / "geoepr.geojson"

URL_GEOJSON = "https://icr.ethz.ch/data/epr/geoepr/GeoEPR-2021.geojson"
URL_EPR_CSV = "https://icr.ethz.ch/data/epr/core/EPR-2021.csv"

app = typer.Typer(add_completion=False, help=__doc__)


def _download(url: str, dst: Path) -> None:
    if dst.exists() and dst.stat().st_size > 100_000:
        typer.echo(f"  • кэш: {dst.name} ({dst.stat().st_size / 1e6:.2f} МБ)")
        return
    typer.echo(f"  • качаю {url}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    with httpx.stream("GET", url, follow_redirects=True, timeout=300.0) as r:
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


def _load_epr_status(csv_path: Path) -> dict[int, str]:
    """Возвращает {gwgroupid: status} для записей с самым свежим to-годом.
    Статус хранится в EPR-2021.csv отдельно от геометрии в GeoEPR.
    """
    import csv
    by_id: dict[int, tuple[int, str]] = {}  # gwgroupid → (to_year, status)
    with csv_path.open(encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                gwgroupid = int(row["gwgroupid"])
                to_year = int(row.get("to") or 0)
            except (KeyError, ValueError, TypeError):
                continue
            status = (row.get("status") or "").strip().lower()
            existing = by_id.get(gwgroupid)
            if existing is None or to_year > existing[0]:
                by_id[gwgroupid] = (to_year, status)
    return {gid: st for gid, (_y, st) in by_id.items()}


@app.command()
def main() -> None:
    geojson_raw = RAW_DIR / "GeoEPR-2021.geojson"
    csv_raw = RAW_DIR / "EPR-2021.csv"
    _download(URL_GEOJSON, geojson_raw)
    _download(URL_EPR_CSV, csv_raw)

    typer.echo(f"  • статусы из {csv_raw.name}…")
    status_by_gwgroupid = _load_epr_status(csv_raw)
    typer.echo(f"  • найдено статусов: {len(status_by_gwgroupid)}")

    typer.echo(f"  • парсинг {geojson_raw.name}…")
    data = json.loads(geojson_raw.read_text())
    feats_in = data.get("features", [])
    typer.echo(f"  • полигонов в исходнике: {len(feats_in)}")

    # Берём только текущие снапшоты (to ≥ 2017) и присоединяем status из EPR.
    feats_out = []
    statuses: dict[str, int] = {}
    for f in feats_in:
        p = f.get("properties", {}) or {}
        try:
            to_int = int(p.get("to") or 0)
        except (TypeError, ValueError):
            to_int = 0
        if to_int < 2017:
            continue
        gwgroupid = p.get("gwgroupid")
        status = status_by_gwgroupid.get(gwgroupid, "") if gwgroupid is not None else ""
        statuses[status or "?"] = statuses.get(status or "?", 0) + 1
        out_props = {
            "group": p.get("group"),
            "groupid": p.get("groupid"),
            "gwgroupid": gwgroupid,
            "country": p.get("statename"),
            "status": status,
            "from": p.get("from"),
            "to": p.get("to"),
            "type": p.get("type"),
            "sqkm": p.get("sqkm"),
            "data_source": "academic",
            "source_short": "Cederman et al., GeoEPR-2021 + EPR-2021 (ETH Zürich, CC-BY-NC)",
        }
        feats_out.append({
            "type": "Feature",
            "geometry": f["geometry"],
            "properties": out_props,
        })
    typer.echo(f"  • актуальных групп: {len(feats_out)}")
    typer.echo(f"  • распределение статусов: {sorted(statuses.items(), key=lambda x: -x[1])[:10]}")
    PROCESSED.parent.mkdir(parents=True, exist_ok=True)
    PROCESSED.write_text(
        json.dumps({"type": "FeatureCollection", "features": feats_out}, ensure_ascii=False)
    )
    typer.echo(f"  ✓ {PROCESSED.relative_to(ROOT)}  ({PROCESSED.stat().st_size / 1e6:.1f} МБ)")


if __name__ == "__main__":
    app()
