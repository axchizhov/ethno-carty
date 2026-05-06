"""Скачивание поселений с Wikidata через SPARQL endpoint.

Стратегия: для заданной эпохи делаем несколько запросов (instance of city /
hillfort / archaeological site / human settlement) с фильтром по bbox и дате
основания/функционирования. Потом сводим в CSV.

WDQS timeout = 60 сек. Чтобы не упереться, бьём bbox на полосы по долготе.

Использование:
    uv run python -m pipelines.download_wikidata_settlements --era era_b
    uv run python -m pipelines.download_wikidata_settlements --all
"""
from __future__ import annotations

import csv
import time
from pathlib import Path

import typer
import yaml
from SPARQLWrapper import JSON, SPARQLWrapper
from tenacity import retry, stop_after_attempt, wait_exponential

from pipelines.bbox import BBOX

ROOT = Path(__file__).resolve().parents[1]
ERAS_YAML = ROOT / "catalog" / "eras.yaml"
RAW_DIR = ROOT / "catalog" / "raw"
WDQS_ENDPOINT = "https://query.wikidata.org/sparql"
USER_AGENT = "ethno-carty/0.1 (research; +https://github.com/local)"

# Расширение временного окна — поселение могло возникнуть до начала эпохи и
# существовать в её рамках. Чтобы не пропустить, расширяем границы.
WINDOW_BEFORE_YEARS = 500
WINDOW_AFTER_YEARS = 200

# Прямые классы (без transitive subclass walk — иначе WDQS падает по timeout).
# Расширенный список самых частых instance-of для исторических поселений и
# археологических памятников.
SETTLEMENT_CLASSES = [
    "wd:Q486972",    # human settlement
    "wd:Q839954",    # archaeological site
    "wd:Q57831",     # hillfort / городище
    "wd:Q15661340",  # ancient city
    "wd:Q1497375",   # medieval city
    "wd:Q1549591",   # big city
    "wd:Q3957",      # town
    "wd:Q15284",     # municipality
    "wd:Q133442",    # fortress
    "wd:Q132241",    # castle
    "wd:Q1066984",   # settlement (generic)
    "wd:Q23413",     # citadel
    "wd:Q23397",     # village
    "wd:Q5084",      # hamlet
    "wd:Q570116",    # tourist attraction (часто помечают историч.)
    "wd:Q11750",     # roman city
    "wd:Q1549591",   # large city
    "wd:Q15661340",  # ancient city (повтор для надёжности)
    "wd:Q44539",     # temple
    "wd:Q19953632",  # former settlement
    "wd:Q1187811",   # excavation site
    "wd:Q19610",     # tell (археологический холм)
]

LON_STRIPES = 18  # bbox делим на 18 полос по 20° для глобального охвата
LAT_STRIPES = 4   # 4 полосы по широте

app = typer.Typer(add_completion=False, help=__doc__)


def _load_eras() -> list[dict]:
    return yaml.safe_load(ERAS_YAML.read_text())


def _format_year(year: int) -> str:
    """Wikidata понимает xsd:dateTime; для отрицательных лет нужен формат -YYYY-01-01T00:00:00Z."""
    if year >= 0:
        return f"+{year:04d}-01-01T00:00:00Z"
    return f"{year:05d}-01-01T00:00:00Z"  # -YYYY


def _build_query(
    classes: list[str],
    west: float,
    south: float,
    east: float,
    north: float,
    year_min: int,
    year_max: int,
) -> str:
    """Упрощённый SPARQL без transitive subclass walk (wdt:P31 без P279*).
    Расчёт идёт быстрее, охват меньше — компенсируется расширенным списком
    классов в SETTLEMENT_CLASSES."""
    classes_values = " ".join(classes)
    return f"""
    SELECT DISTINCT ?item ?itemLabel ?coord ?inception ?dissolved
                    ?country ?countryLabel ?population WHERE {{
      VALUES ?cls {{ {classes_values} }}
      ?item wdt:P31 ?cls ;
            wdt:P625 ?coord ;
            wdt:P571 ?inception .
      FILTER(?inception >= "{_format_year(year_min)}"^^xsd:dateTime
          && ?inception <= "{_format_year(year_max)}"^^xsd:dateTime)
      SERVICE wikibase:box {{
        ?item wdt:P625 ?coord .
        bd:serviceParam wikibase:cornerSouthWest "Point({west} {south})"^^geo:wktLiteral .
        bd:serviceParam wikibase:cornerNorthEast "Point({east} {north})"^^geo:wktLiteral .
      }}
      OPTIONAL {{ ?item wdt:P576 ?dissolved . }}
      OPTIONAL {{ ?item wdt:P17 ?country . }}
      OPTIONAL {{ ?item wdt:P1082 ?population . }}
      SERVICE wikibase:label {{
        bd:serviceParam wikibase:language "ru,en".
      }}
    }}
    LIMIT 5000
    """


@retry(stop=stop_after_attempt(4), wait=wait_exponential(min=20, max=300))
def _query(sparql_query: str) -> list[dict]:
    sparql = SPARQLWrapper(WDQS_ENDPOINT, agent=USER_AGENT)
    sparql.setReturnFormat(JSON)
    sparql.setQuery(sparql_query)
    sparql.setTimeout(90)
    return sparql.query().convert()["results"]["bindings"]


def _parse_point(wkt: str) -> tuple[float, float] | None:
    # "Point(36.23 50.0)" → (lon, lat)
    if not wkt.startswith("Point("):
        return None
    inner = wkt[len("Point(") : -1]
    parts = inner.split()
    if len(parts) != 2:
        return None
    try:
        return float(parts[0]), float(parts[1])
    except ValueError:
        return None


def _qid_from_uri(uri: str) -> str:
    return uri.rsplit("/", 1)[-1]


def _stripes(west: float, east: float, n: int) -> list[tuple[float, float]]:
    step = (east - west) / n
    return [(west + i * step, west + (i + 1) * step) for i in range(n)]


def _harvest_era(era: dict, out_csv: Path) -> int:
    year_min = era["date_start"] - WINDOW_BEFORE_YEARS
    year_max = era["date_end"] + WINDOW_AFTER_YEARS
    typer.echo(f"==> Эпоха {era['id']}: окно [{year_min}; {year_max}] CE")

    rows: list[dict] = []
    seen: set[str] = set()
    # 2D-сетка: lon × lat. На каждый chunk своя SPARQL-query.
    for w, e in _stripes(BBOX.west, BBOX.east, LON_STRIPES):
        for s, n in _stripes(BBOX.south, BBOX.north, LAT_STRIPES):
            typer.echo(f"  · lon {w:.0f}..{e:.0f}°, lat {s:.0f}..{n:.0f}°")
            try:
                results = _query(
                    _build_query(SETTLEMENT_CLASSES, w, s, e, n, year_min, year_max)
                )
            except Exception as ex:  # noqa: BLE001
                typer.echo(f"    ✗ {type(ex).__name__}: {ex}")
                continue
            for r in results:
                qid = _qid_from_uri(r["item"]["value"])
                if qid in seen:
                    continue
                seen.add(qid)
                coord = _parse_point(r["coord"]["value"])
                if coord is None:
                    continue
                lon, lat = coord
                rows.append(
                    {
                        "qid": qid,
                        "name": r.get("itemLabel", {}).get("value", ""),
                        "lat": lat,
                        "lon": lon,
                        "inception": r.get("inception", {}).get("value", ""),
                        "dissolved": r.get("dissolved", {}).get("value", ""),
                        "country": r.get("countryLabel", {}).get("value", ""),
                        "population": r.get("population", {}).get("value", ""),
                    }
                )
            time.sleep(1.5)  # вежливость к WDQS

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["qid", "name", "lat", "lon",
                        "inception", "dissolved", "country", "population"],
        )
        writer.writeheader()
        writer.writerows(rows)
    typer.echo(f"  ✓ сохранено {len(rows)} записей → {out_csv.relative_to(ROOT)}")
    return len(rows)


@app.command()
def main(
    era: str = typer.Option(None, help="ID эпохи из catalog/eras.yaml. Если пусто — все."),
    all_eras: bool = typer.Option(False, "--all", help="Скачать для всех эпох."),
) -> None:
    eras = _load_eras()
    if all_eras:
        targets = eras
    elif era:
        targets = [e for e in eras if e["id"] == era]
        if not targets:
            raise typer.BadParameter(f"Эпоха не найдена: {era}")
    else:
        # По умолчанию — эпоха Б (приоритет MVP-1).
        targets = [e for e in eras if e["id"] == "era_b"]

    for ed in targets:
        out = RAW_DIR / f"wikidata_{ed['id']}.csv"
        _harvest_era(ed, out)


if __name__ == "__main__":
    app()
