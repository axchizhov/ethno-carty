"""Целостность catalog/settlements/*.csv.

Главный риск — запятая без кавычек в текстовом поле (названии, source_full):
колонки сдвигаются, а build_pmtiles_vectors молча пропускает строку (lat не
число) или кладёт год из источника в wikidata_qid.
"""
import csv
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CATALOGS = sorted((ROOT / "catalog" / "settlements").glob("*.csv"))
COLUMNS = [
    "id", "name_ru", "name_en", "lat", "lon", "date_start", "date_end", "date_uncertain",
    "pop_estimate", "pop_estimate_quality", "culture_id", "role", "description_ru",
    "source_short", "source_full", "wikidata_qid", "data_source", "description_source",
]
DATA_SOURCE = {"academic", "wikidata", "osm", "natural_earth", "ai_synthesized",
               "ai_sketch", "ai_sketch_from_sources"}
# Палитра культур фронтенда: точка с неизвестным culture_id рисуется серой.
CULTURE_IDS = set(re.findall(r"^\s+(\w+):\s+\{ rgb:", (ROOT / "web" / "app.js").read_text(), re.M))


def _rows(path: Path) -> list[list[str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.reader(f))


@pytest.mark.parametrize("path", CATALOGS, ids=lambda p: p.name)
def test_header(path: Path) -> None:
    assert _rows(path)[0] == COLUMNS


@pytest.mark.parametrize("path", CATALOGS, ids=lambda p: p.name)
def test_rows(path: Path) -> None:
    rows = _rows(path)
    errors = []
    for ln, row in enumerate(rows[1:], start=2):
        if len(row) != len(COLUMNS):
            errors.append(f"{ln}: колонок {len(row)} вместо {len(COLUMNS)} (запятая без кавычек?)")
            continue
        r = dict(zip(COLUMNS, row, strict=True))
        where = f"{ln} [{r['id']}]"
        try:
            lat, lon = float(r["lat"]), float(r["lon"])
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                errors.append(f"{where}: координаты вне диапазона")
        except ValueError:
            errors.append(f"{where}: lat/lon не числа")
        try:
            if int(r["date_start"]) > int(r["date_end"]):
                errors.append(f"{where}: date_start > date_end")
        except ValueError:
            errors.append(f"{where}: даты не целые числа")
        if r["wikidata_qid"] and not re.fullmatch(r"Q\d+", r["wikidata_qid"]):
            errors.append(f"{where}: wikidata_qid={r['wikidata_qid']!r}")
        if r["data_source"] not in DATA_SOURCE:
            errors.append(f"{where}: data_source={r['data_source']!r}")
        if r["role"] not in ("focus", "neighbor"):
            errors.append(f"{where}: role={r['role']!r}")
        if r["culture_id"] not in CULTURE_IDS:
            errors.append(f"{where}: culture_id не в палитре web/app.js: {r['culture_id']!r}")
        if not (r["source_short"] or r["source_full"] or r["wikidata_qid"]):
            errors.append(f"{where}: нет источника")
    assert not errors, "\n".join(errors)


@pytest.mark.parametrize("path", CATALOGS, ids=lambda p: p.name)
def test_ids_unique(path: Path) -> None:
    # Уникальность — внутри файла эпохи: одно место в разных эпохах (nb_krakow) — норма.
    ids = [row[0] for row in _rows(path)[1:]]
    dupes = {i for i in ids if ids.count(i) > 1}
    assert not dupes, dupes
