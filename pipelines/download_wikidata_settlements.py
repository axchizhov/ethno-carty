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

# Классы (instance of, transitively): человеческое поселение, городище,
# археологический памятник, средневековый город и т.п.
SETTLEMENT_CLASSES = [
    "wd:Q486972",   # human settlement
    "wd:Q839954",   # archaeological site
    "wd:Q57831",    # hillfort / городище
    "wd:Q15661340", # ancient city
    "wd:Q1497375",  # medieval city
]

LON_STRIPES = 8  # bbox делим на 8 полос по долготе для обхода таймаута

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
    classes_values = " ".join(classes)
    return f"""
    SELECT DISTINCT ?item ?itemLabel ?itemDescription ?coord ?inception ?dissolved
                    ?country ?countryLabel ?population WHERE {{
      VALUES ?cls {{ {classes_values} }}
      ?item wdt:P31/wdt:P279* ?cls ;
            wdt:P625 ?coord .
      OPTIONAL {{ ?item wdt:P571 ?inception . }}
      OPTIONAL {{ ?item wdt:P576 ?dissolved . }}
      OPTIONAL {{ ?item wdt:P17 ?country . }}
      OPTIONAL {{ ?item wdt:P1082 ?population . }}
      SERVICE wikibase:box {{
        ?item wdt:P625 ?coord .
        bd:serviceParam wikibase:cornerSouthWest "Point({west} {south})"^^geo:wktLiteral .
        bd:serviceParam wikibase:cornerNorthEast "Point({east} {north})"^^geo:wktLiteral .
      }}
      FILTER(
        (BOUND(?inception) && ?inception >= "{_format_year(year_min)}"^^xsd:dateTime
                          && ?inception <= "{_format_year(year_max)}"^^xsd:dateTime)
        || (BOUND(?dissolved) && ?dissolved >= "{_format_year(year_min)}"^^xsd:dateTime
                              && ?dissolved <= "{_format_year(year_max)}"^^xsd:dateTime)
      )
      SERVICE wikibase:label {{
        bd:serviceParam wikibase:language "ru,en".
      }}
    }}
    LIMIT 10000
    """


@retry(stop=stop_after_attempt(3), wait=wait_exponential(min=10, max=120))
def _query(sparql_query: str) -> list[dict]:
    sparql = SPARQLWrapper(WDQS_ENDPOINT, agent=USER_AGENT)
    sparql.setReturnFormat(JSON)
    sparql.setQuery(sparql_query)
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
    for w, e in _stripes(BBOX.west, BBOX.east, LON_STRIPES):
        typer.echo(f"  · полоса {w:.0f}…{e:.0f}°")
        try:
            results = _query(
                _build_query(
                    SETTLEMENT_CLASSES, w, BBOX.south, e, BBOX.north, year_min, year_max
                )
            )
        except Exception as ex:  # noqa: BLE001
            typer.echo(f"    ✗ ошибка: {ex}")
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
                    "description": r.get("itemDescription", {}).get("value", ""),
                    "lat": lat,
                    "lon": lon,
                    "inception": r.get("inception", {}).get("value", ""),
                    "dissolved": r.get("dissolved", {}).get("value", ""),
                    "country": r.get("countryLabel", {}).get("value", ""),
                    "population": r.get("population", {}).get("value", ""),
                }
            )
        time.sleep(1.0)  # вежливость к WDQS

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=["qid", "name", "description", "lat", "lon",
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
