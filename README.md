# ethno-carty

Локально запускаемая интерактивная карта для качественного визуального изучения связи климата, рельефа и расселения людей в разные исторические эпохи. Глобальный охват, фокус — Северная Евразия.

## Цель

Инструмент для исследования зависимости расселения, хозяйства и культурных контактов от природных условий (климат, рельеф, водные пути) в широком временном диапазоне (от Позднего ледникового максимума до современности).

Использование — личное, локальное, итеративное. Курация данных и постановка вопросов — пользователем; реализация — Claude Code.

## Возможности

### Карта (web UI)

- **Глобальный охват**: bbox `−180…180 × −60…85`. Реки и города всех континентов, моря и горы, страны и их границы.
- **Хронологии разных культурных традиций** (`catalog/chronologies.yaml`): универсальная археологическая, Россия, Китай, Иран, Средняя Азия. Расширяется одним YAML-блоком.
- **Эпохи** — выпадающий список + переключение стрелками `←/→` клавиатуры. Подпись с диапазоном дат.
- **Климатический слой** — стрелки `↑/↓` переключают слои; селектор сгруппирован по разделам (`<optgroup>`).
- **Поселения** — KDE-heatmap по культурам, цветные точки поверх. Чекбоксы для каждой культуры + кнопки «Все/Никто».
- **Климатические слои** — Кеппен-Гейгер (31 класс по Peel et al. 2007, **глобально**), T января/июля, осадки июля, сезонность T (bio4) и осадков (bio15) — все на основе WorldClim 2.1 (1970–2000). Легенда Кеппена в боковой панели. По умолчанию открывается Кеппен.
- **Климатограф** — двойной клик в любой точке карты → 12 месяцев T (линия) + осадки (бары) на Chart.js.
- **Современная география** (Natural Earth 10m):
  - Реки, озёра, моря, заливы — с подписями.
  - Стрелки направления течения рек (точки с заранее посчитанным `bearing`).
  - Города (scalerank ≤ 4) с подписями для городов > 200 тыс.
  - Горы, плато, низменности, пустыни, тундра, полуострова — полигоны с категорией NE.
  - Подписи стран и пунктирно-красные границы.
- **Природно-исторические макрозоны** — 9 полигонов (тундра, тайга, лес, лесостепь, степь, Кавказ, Средняя Азия, Внутренняя Азия, Дальний Восток).
- **OSM Historic** — 11k+ объектов `archaeological_site` и `fort` (опционально, без датировки).
- **AI-сгенерированные слои** (с явным предупреждением в попапе):
  - Полигоны культурных ареалов для эпохи Б (15 культур: Древняя Русь, Хазария, Волжская Булгария, Византия и др.).
  - Кочевые маршруты — летние/зимние пастбища, сезонные кочёвки, направленные миграции (печенеги, мадьяры, тюрки Семиречья, хазары).
- **Кликабельность гео-объектов** (опц. чекбокс) — попап с названием, типом, ссылкой на ru.wikipedia.org. При вложенных полигонах выбирается самый малый по bbox (Малый Кавказ внутри Кавказа). Выбранный объект подсвечивается жёлтым с оранжевой обводкой; `Esc` сбрасывает.

### Курированные каталоги поселений

- **Эпоха Б** (`era_B_rus_8_10c.csv`) — Древняя Русь VIII–X вв.: 110 точек focus + соседи (Старая Ладога, Гнёздово, Тимерёво, Сарское, Киев, Чернигов, Хазарский каганат, Волжская Булгария, Византия и др.).
- **Эпоха Muscovy** (`era_muscovy.csv`) — Московское царство 1480–1700: 73 точки. Москва, Тверь, Новгород, Псков; Сибирские остроги (Тюмень, Тобольск, Енисейск, Якутск, Албазин, Охотск, Камчатка); ВКЛ, Османская империя, Шведское королевство, Крымское/Казанское/Астраханское/Сибирское ханства, Ногайская Орда, Калмыцкое ханство, казахские жузы.
- Каждая запись имеет поле `data_source` (см. ниже).

### Pipeline'ы (Python)

- `download_worldclim.py` — WorldClim 2.1 30″ (T, Pr, bio).
- `download_natural_earth.py` — реки, озёра, города, моря, физические полигоны, границы и страны (NE 10m).
- `download_wikidata_settlements.py` — SPARQL по эпохам с делением bbox на полосы; кандидаты в `catalog/raw/wikidata_<era>.csv`.
- `download_osm_historic.py` — Overpass `historic=archaeological_site|fort` по 2D-сетке с fallback на 3 зеркала.
- `build_pmtiles_raster.py` — climate COG → RGB по colormap → MBTiles → PMTiles.
- `build_pmtiles_vectors.py` — settlements + cultures + nomadic + regions + geography + osm в один PMTiles (5 source-layers).
- `build_koppen.py` — реализация классификации Peel et al. 2007 из помесячных T и осадков.

## Архитектурные решения

| Решение | Выбор | Обоснование |
|---|---|---|
| Карта | **MapLibre GL JS** | плавный зум, стайлинг, кириллица из demotiles glyphs |
| Доставка слоёв | **PMTiles** (растры и векторы) | один файл, читается прямо браузером с HTTP Range, без сервера тайлов |
| Сервер | **FastAPI**, минимально | `/chronologies`, `/regions`, `/climatograph?lat=&lon=&era=`, раздача PMTiles с Range и статики |
| Палеоклимат | **CHELSA-TraCE21k v1.0** (CC0, 30″, шаг 100 лет) | согласованный временной ряд 21k BP → 1990 CE *(в плане, не реализовано)* |
| Современный климат | **WorldClim 2.1** (30″, baseline 1970–2000) | как якорь для современных эпох |
| Hillshade подложка | **ESRI World Hillshade** raster tiles + **ESRI World Physical Map** | без локальных данных |
| Точки поселений | **ручная курация** + Wikidata SPARQL + OSM Overpass | для славянских/древнерусских поселений нет открытой международной БД |
| Полигоны культур | **AI-эскизы Claude** с явным `ai_warning` | оцифровка по сканам атласов отложена |
| Подписи | demotiles.maplibre.org glyphs (кириллица + латиница) | без кастомного шрифт-сервера |

## Структура проекта

```
ethno-carty/
├── catalog/
│   ├── chronologies.yaml          # хронологии (universal, russia, china, iran, central_asia)
│   ├── eras.yaml                  # legacy alias для universal
│   ├── regions.geojson            # 9 природно-исторических макрозон
│   ├── settlements/               # курированные точки поселений (CSV per эпоха)
│   │   └── era_B_rus_8_10c.csv    # 110 точек: Древняя Русь + соседи
│   ├── cultures/                  # AI-полигоны культурных ареалов (GeoJSON)
│   │   └── era_B.geojson          # 15 ареалов с derivation: ai_sketch
│   ├── nomadic/                   # кочевые слои (полигоны/линии/стрелки)
│   │   └── era_B_nomadic.geojson  # 12 объектов
│   └── raw/                       # сырые загрузки (Wikidata CSV, OSM GeoJSON)
├── pipelines/
│   ├── bbox.py                    # глобальный BBOX
│   ├── manifest.py                # идемпотентность загрузок
│   ├── download_worldclim.py
│   ├── download_natural_earth.py
│   ├── download_wikidata_settlements.py
│   ├── download_osm_historic.py
│   ├── build_pmtiles_raster.py
│   ├── build_pmtiles_vectors.py
│   └── build_koppen.py
├── server/app.py                  # FastAPI
├── web/                           # фронтенд (MapLibre + pmtiles.js + Chart.js)
│   ├── index.html
│   ├── app.js
│   └── style.json
├── scripts/run.py                 # запуск сервера + браузера
└── data/                          # gitignored
    ├── raw/                       # WorldClim/NE как скачали
    ├── processed/                 # NetCDF/COG/GeoJSON после обработки
    └── pmtiles/                   # финальные PMTiles
```

## Запуск

Требования: macOS, Python 3.12, [uv](https://github.com/astral-sh/uv), `tippecanoe` и `pmtiles` (через `brew install tippecanoe pmtiles`).

```bash
# Один раз
uv sync

# Скачать и обработать данные (несколько часов)
uv run python -m pipelines.download_worldclim
uv run python -m pipelines.download_natural_earth
uv run python -m pipelines.download_wikidata_settlements --all
uv run python -m pipelines.download_osm_historic
uv run python -m pipelines.build_pmtiles_raster
uv run python -m pipelines.build_koppen
uv run python -m pipelines.build_pmtiles_vectors

# Запустить
uv run python scripts/run.py            # → http://localhost:8000/
```

## Модель данных

### `chronologies.yaml`

Список хронологий, каждая со своими `eras`. Эпоха имеет `id`, `name_ru`, `date_start/date_end` (годы CE, отрицательные для BCE), опц. `climate_slice_bp` (год BP для CHELSA-среза), опц. `era_id_compat` (список совместимых era_id из каталогов поселений для backward-compat).

### `settlements/<era>.csv`

`id, name_ru, name_en, lat, lon, date_start, date_end, date_uncertain, pop_estimate, pop_estimate_quality, culture_id, role, description_ru, source_short, source_full, wikidata_qid`.

`role` ∈ `{focus, neighbor}`. `pop_estimate_quality` ∈ `{unknown, rough_order, estimated, documented}`.

### `cultures/<era>.geojson` и `nomadic/<era>.geojson`

Полигоны/линии с обязательным `properties.derivation` (например `ai_sketch`, `ai_sketch_from_sources`) и `ai_warning`. В попапе на карте предупреждение показывается жёлтой плашкой.

### Поле `data_source` (происхождение данных)

Каждая запись в каталогах имеет явное указание происхождения:

- `academic` — из академического источника (книга/статья).
- `wikidata` — из Wikidata SPARQL по QID.
- `osm` — из OpenStreetMap.
- `natural_earth` — из NE.
- `ai_synthesized` — описание/атрибут составлен Claude (но координаты/даты — из источника). Обычно для курируемых поселений.
- `ai_sketch`, `ai_sketch_from_sources` — AI-эскиз геометрии (полигоны культур, кочевья). Обязателен `ai_warning`.

В попапе settlement рядом с названием отображается значок происхождения: зелёный для верифицируемых источников, жёлтый для AI. Hover-подсказка раскрывает полное название источника.

### Правило сопоставления эпохи и точки

Точка попадает в эпоху, если её `era_id` входит в `[era.id, ...era.era_id_compat]`, либо `[date_start, date_end] ∩ [era_start, era_end] ≠ ∅`.

## Источники данных и лицензии

| Источник | Что | Лицензия |
|---|---|---|
| [WorldClim 2.1](https://www.worldclim.org/data/worldclim21.html) | T, Pr, bio (1970–2000) | свободно для нон-комм |
| [CHELSA-TraCE21k](https://chelsa-climate.org/chelsa-trace21k/) | палеоклимат, 21k BP → 1990 (план) | CC0 |
| [Natural Earth 10m](https://www.naturalearthdata.com/) | реки, озёра, города, моря, физические зоны, границы | public domain |
| [Wikidata SPARQL](https://query.wikidata.org/) | поселения и города | CC0 |
| [OpenStreetMap (Overpass)](https://overpass-api.de/) | archaeological_site, fort | ODbL |
| [ESRI World Hillshade / Physical](https://services.arcgisonline.com/) | подложка рельефа | свободно для нон-комм |
| Археологические данные | курация по [Кирпичников](https://en.wikipedia.org/wiki/Anatoly_Kirpichnikov), Носов, Седов, Леонтьев, Толочко, Плетнёва и др. | в `source_full` каждой точки |

## Что в работе

- **Фаза 2** — курация каталогов поселений для остальных эпох universal-хронологии и для исторических хронологий (russia/china/iran/central_asia). Wikidata SPARQL для палеолитических-мезолитических-неолитических эпох вернул ~0 точек (нет в базе или WDQS отдал HTTP-ошибки на глобальном bbox); курация идёт в основном из академических источников.

## Что в планах

### Фаза 2 — каталоги для всех эпох (вне эпохи Б)

Курация `catalog/settlements/<era>.csv` + AI-полигоны + кочевые слои для остальных эпох universal-хронологии (LGM, late_paleolithic, mesolithic, neolithic, bronze, scythian, sarmatian, migration_period, era_a, rus_pre_mongol, rus_mongol_yoke, post_horde) и для исторических хронологий (russia/china/iran/central_asia).

### Фаза 3 — палеоклимат CHELSA-TraCE21k

Скачать срезы для каждой эпохи; `build_koppen --source chelsa_<era>` → палео-Кеппен на каждую эпоху (видна миграция климат-зон). `/climatograph` читает NetCDF соответствующей эпохи.

### Фаза 4 — полировка

Тоггл «строгая датировка / пересечения», прозрачность точки пропорциональна доле пересечения, hover-tooltip, сравнительный split-view двух эпох.

## Известные ограничения

- **AI-полигоны культурных ареалов и кочевых маршрутов** — нарисованы Claude по памяти на основе общих сведений, без сверки с академическими атласами. Точность ±1–2°. Используются как эскиз для разведки; в попапе явно помечены `ai_warning`.
- **Эпохи в universal-хронологии** одни на всю Северную Евразию — упрощение. Региональные различия (бронза на Кавказе с −3500, в тайге с −1500) учтены только в `eras.yaml.regional_dates`, не используются в фильтрации (раньше использовались, потом убраны как путающие).
- **OSM Historic** не имеет точных датировок у большинства объектов — слой контекстный, не интегрирован в каталог эпох.
- **Wikidata** возвращает HTTP-ошибки на полосах с большим объёмом (504, EndPointInternalError) — скрипт пропускает с retry, часть точек теряется. Можно перезапускать.
