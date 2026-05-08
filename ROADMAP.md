# Roadmap

После релиза `v0.1.0` (3-слойная архитектура: современная природа / историческая физика / культурный оверлей) остались следующие задачи. Каждая независима — порядок не критичен.

---

## Фаза 3 — Культурный оверлей (продолжение)

### 3.1 Wikidata SPARQL для всех эпох

Перезапустить `pipelines/download_wikidata_settlements.py --all` с упрощённым SPARQL-запросом (15 instance-of классов вместо transitive `wdt:P279*`), 2D-сетка 18×4 lon×lat, retry с back-off до 5 минут. Цель — 50–500 кандидатов на эпоху в `catalog/raw/wikidata_<era>.csv`. Потом ручная курация в `catalog/settlements/<era>.csv`.

**Стопор**: Wikidata SPARQL стабильно падает на больших полосах (HTTPError, EndPointInternalError). Нужен мониторинг и докатка отдельных регионов.

Время: 2–4 ч в фоне на сетевые ошибки + повторы.

### 3.2 Курация остальных эпох

`catalog/settlements/<era>.csv` + опц. `catalog/cultures/<era>.geojson` для эпох:

| Эпоха | Хронология | Приоритет | Источники |
|---|---|---|---|
| muscovy | russia | завершить (точки готовы; нужны AI-полигоны и кочевые) | средневек. атласы |
| bronze | universal | высокий: ямная, катакомбная, срубная, фатьяновская, андроновская | Кузьмина 2013 |
| scythian + sarmatian | universal | курганы, греч. колонии, савроматы, саки, тагарская | Алексеев 2010 |
| era_a | universal | Зимно, Хотомель, Пастырское, Колочин (~30 точек) | Седов 1995 |
| rus_pre_mongol + rus_mongol_yoke | russia | Удельные княжества + Орда | Русина 2012 |
| migration_period | universal | гунны, авары, готы, славяне, ранние тюрки | Артамонов 2002 |
| neolithic | universal | Триполье, ямочно-гребенчатая, КЛЛК | Тимофеев 2003 |
| mesolithic, late_paleolithic, lgm | universal | палеолит/мезолит, минимум знаковых памятников | Аникович 2007 |
| china/iran/central_asia ист. | свои хронологии | топ-10 династич. городов на хронологию | региональные атласы |

Каждая запись — обязательно с `data_source` (`academic` / `wikidata` / `osm` / `ai_synthesized`). См. `CLAUDE.md` § Conventions.

После каждой эпохи: ребилд `vectors.pmtiles`, обновление `CULTURE_COLORS` в `web/app.js`, README.

Время: 1–2 ч на эпоху × ~12 эпох = большая работа, идёт по интересу.

### 3.4 Pytest-каркас для каталогов

- pandera-схема для `catalog/settlements/<era>.csv`: lat/lon ranges, обязательность хотя бы одного из `source_short` / `wikidata_qid`, enum `data_source`.
- Аналогичные схемы для `catalog/cultures/<era>.geojson`, `catalog/nomadic/<era>.geojson`, `catalog/maritime/<era>.geojson`.
- `tests/test_catalog.py` — прогон всех CSV/GeoJSON через схему, fail-fast при нарушении.

Файлы: `tests/test_catalog.py`. Время: ~1 час.

---

## Фаза 4 — улучшения (не блокирующие)

### 4.1 Beck 2018 Кеппен (современный)

Сейчас `koppen.pmtiles` строится из WorldClim 2.1 (1970–2000) по Peel et al. 2007. Beck 2018 (Sci. Data 5:180214) даёт baseline 1991–2020 и более строгие критерии C-класса — Туран/Иран/Анатолия корректно уходят из Csa в BSk, что лучше совпадает с консенсусом и Алисовским «субтропич. конт. полусух».

Шаги:
- Скачать `Beck_KG_V1_present_0p0083.tif` с figshare (article 6396959), ~92 МБ.
- `pipelines/build_koppen_beck.py`: int-классы (1..30) → recolor по существующей палитре `KOPPEN_LABELS` → 3857 → PMTiles.
- Заменить `data/pmtiles/koppen.pmtiles` на Beck-версию.
- `server/app.py`: новый endpoint `/koppen_at?lat=&lon=` для точечного сэмпла Beck-растра (для отображения в правой панели).
- `web/app.js`: для bgLayer='climate'+'koppen' fetch /koppen_at вместо клиентского `classifyKoppen` (Peel). Палео-Кеппен остаётся на Peel — Beck не публикует палео-варианты.
- README/CLAUDE: пометить разные источники для современного и палео.

Время: ~3 часа.

### 4.2 Полностью оффлайн режим

Сейчас базовая карта (ESRI Physical, ESRI Hillshade, Esri Imagery) + шрифты MapLibre demotiles + JS-библиотеки с unpkg.com — все онлайн. Для работы без сети:

- Заменить ESRI raster на локальный (Natural Earth Hypsometric Tinted GeoTIFF → PMTiles, ~250 МБ).
- Скачать MapLibre Noto fontstack локально, `web/fonts/`, поправить `glyphs` в `style.json`.
- Скачать `maplibre-gl.js`, `pmtiles.js`, `chart.umd.min.js` в `web/vendor/`.

Время: 1–2 часа + 250–300 МБ к репозиторию.

### 4.3 3D-глобус

MapLibre 5.x поддерживает `projection: { type: 'globe' }`. Один config-флаг + апгрейд библиотеки. Цена:

- Обновление зависимости MapLibre 4.7.1 → 5.x: ~1–3 часа (проверить совместимость кастомных слоёв и иконок).
- Производительность: −30..50 % (больше треугольников на тайл).

Дальше — terrain extrusion (3D-рельеф из GMTED2010 как terrain-rgb), но это +300–500 МБ данных и ещё несколько часов работы.

### 4.4 Split-view сравнения двух эпох

Изначально был в плане v2 как опциональный, удалён. Можно вернуть через [maplibre-gl-compare](https://github.com/maplibre/maplibre-gl-compare): два MapLibre-инстанса бок о бок, синхронные пан/зум, drag-разделитель. Полезно для презентаций/публикаций; для интерактивной разведки — стрелки `←/→` уже работают.

Время: 3–5 часов.

---

## Прочие технические долги

- **gdd10 .tif** в `data/processed/worldclim/` — осиротел после удаления из чипов. Можно удалить (~50 МБ).
- **bio_5/6/8-11/16-19** .tif — то же.
- **Фаза 3.1 Wikidata** старые `catalog/raw/wikidata_*.csv` — частично пустые, можно перезапустить.

---

## Verification (после реализации)

```bash
# 3.1 Wikidata
ls catalog/raw/wikidata_bronze.csv  # > 0 строк после re-run

# 3.2 Курация
ls catalog/settlements/era_bronze.csv catalog/settlements/era_scythian.csv
uv run python -m pipelines.build_pmtiles_vectors  # успешно

# 3.4 Pytest
uv run pytest tests/test_catalog.py  # все проходят

# 4.1 Beck
uv run python -m pipelines.build_koppen_beck
ls data/pmtiles/koppen.pmtiles  # обновлён, размер изменился
curl "http://127.0.0.1:8000/koppen_at?lat=41.31&lon=69.24" | jq '.code'  # ≠ Csa для Ташкента (ожидаем BSk)
```

---

См. также:
- `README.md` — что есть сейчас
- `CLAUDE.md` — соглашения проекта и архитектура
- v0.1.0 release: коммит `45137f0` (master), tag `v0.1.0`
