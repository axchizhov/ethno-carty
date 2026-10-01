# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Workflow rule (non-negotiable)

**После любого добавления или изменения функциональности обязательно обновить:**

1. **`README.md`** — разделы «Возможности», «Архитектурные решения», «Структура проекта», «Источники данных», «Что в работе/планах», «Известные ограничения» (только те, что затронуты).
2. **`CLAUDE.md`** — если меняются архитектура верхнего уровня, ключевые соглашения, набор хронологий или источников.

Без обновления документации изменение считается незавершённым.

## Authorizations

- **Коммиты без подтверждения**: пользователь явно разрешил делать `git commit` без явного подтверждения для этого проекта. Использовать осмысленные сообщения (нескольких строк), коммитить логически связные изменения. Пуш в remote — только по явному запросу.
- **Действия, всё ещё требующие подтверждения**:
  - `git push`, force-push, изменение `git config`.
  - **Удаление данных** (`data/raw/`, `data/processed/`, `catalog/raw/`, `data/pmtiles/`) — даже если они выглядят промежуточными.
  - Удаление веток.

## Common commands

```bash
# Установка (один раз):
uv sync
brew install tippecanoe pmtiles

# Полная сборка данных (часы):
uv run python -m pipelines.download_worldclim
uv run python -m pipelines.download_natural_earth
uv run python -m pipelines.download_wikidata_settlements --all
uv run python -m pipelines.download_osm_historic
uv run python -m pipelines.download_biomes_wwf
uv run python -m pipelines.download_minerals
uv run python -m pipelines.download_dem
uv run python -m pipelines.download_soils
uv run python -m pipelines.download_hyde
uv run python -m pipelines.download_geoepr
uv run python -m pipelines.download_murdock
uv run python -m pipelines.download_glottolog
uv run python -m pipelines.build_pmtiles_raster
uv run python -m pipelines.build_soils_pmtiles
uv run python -m pipelines.build_hyde_pmtiles
uv run python -m pipelines.build_koppen
uv run python -m pipelines.build_pmtiles_vectors
uv run python -m pipelines.build_search_index      # индекс поиска мест из NE (секунды)

# Только перебилд PMTiles после правки catalog/* (быстро):
uv run python -m pipelines.build_pmtiles_vectors

# Запуск сервера:
uv run python scripts/run.py             # http://localhost:8000/, открывает браузер
uv run python scripts/run.py --no-browser

# Линтинг:
uv run ruff check .
uv run ruff format .

# Тесты (целостность каталогов поселений, endpoints, time_axis):
uv run pytest
```

После любых правок в `catalog/*` или `data/processed/geography.geojson` нужен перебилд `vectors.pmtiles`. После правок в `web/*.{html,js,json}` рестарт сервера не требуется — Cmd+Shift+R в браузере.

## Architecture (big picture)

Поток данных: **внешние источники → pipelines → `data/processed` → tippecanoe/rasterio → `data/pmtiles` → MapLibre (browser) ↔ FastAPI**.

**3-слойная модель данных** (с v2, ветка `decoupled-layers`) — UI-панель и логика разделяют:

1. **Современная физическая основа** (НЕ зависит от исторического времени): WorldClim, Natural Earth, RESOLVE биомы, GMTED DEM, ISRIC SoilGrids, USGS MRDS минералы, HYDE 3.3 (исторические снапшоты населения, но всё равно «современный набор»). Видна постоянно как опорный слой.
2. **Историческая физика** (новый слой v2 — палеоклимат + палеобиомы): CHELSA-TraCE21k 21 kyr BP → 1990 CE, 15 дискретных стопов; Beyer 2020 палеобиомы. Управляется собственным слайдером `year_ce`. Sync-toggle с эпохой для удобства.
3. **Культурный оверлей** (зависит от эпохи): поселения, культуры (KDE-heatmap), AI-полигоны, кочевые маршруты, морские пути. Фильтруется по выбранной эпохе из `catalog/chronologies.yaml`.

Источники объединены в один **`vectors.pmtiles`** (текущая версия — 11 source-layers: `settlements`, `cultures`, `nomadic`, `maritime`, `geography`, `osm_historic`, `biomes`, `minerals`, `ethnic_groups`, `murdock`, `glottolog_languages`). Климат и палеоклимат — отдельные растровые PMTiles на переменную/срез (`tavg_01.pmtiles`, …, `bio_1_paleo_-4000.pmtiles`).

UI-панель **(после v2)** — три сворачиваемых блока: «Природа и среда» (chips: климат / биомы / GeoEPR + контекстные оверлеи), «Историческая динамика» (radio: палеоклимат / **палео-биомы Beyer** / HYDE — со своими временными слайдерами), «Народы и культуры эпохи» (поселения / культуры / кочевые / морские пути, привязка к эпохе). Все радио-варианты «Подложки» делят одну группу `name="bg-layer"` несмотря на разнесение по двум блокам — mutual exclusivity сохраняется.

**Хронологии (`catalog/chronologies.yaml`)** — несколько культурных традиций (universal, russia, china, iran, central_asia), каждая со своим набором эпох. UI-селектор переключает хронологию → перестраивается список эпох → фильтруются точки по диапазону дат текущей эпохи. Поле `era_id_compat` обеспечивает обратную совместимость старых каталогов (`era_b`) с новыми эпохами (`kievan_rus`).

**Две временные оси.** Состояние UI имеет две независимые «временных» переменные:
- **`era`** (категориальная) — выбор из `chronologies.yaml`; фильтрует поселения/культуры (Блок 3), подписывает климатограф; передаётся в `/climatograph?era=`.
- **`year_ce`** (непрерывная, 15 стопов TIME_AXIS) — индекс палео-стопа; управляет растровой палео-подложкой (`bio_*_paleo_<year_ce>.pmtiles`, `biomes_beyer_<year_ce>.pmtiles`) и колонкой «палео» в правой панели; передаётся в `/paleo_bio?year_ce=` и `/biome_beyer?year_ce=`.

Toggle «синхронизировать с эпохой» (по умолчанию on) делает year_ce ≈ midpoint выбранной эпохи. Сняв sync, можно показывать культурный слой одной эпохи на палеоклимате другой.

**Heatmap-первичность**: культурный слой — это KDE-heatmap по точкам поселений с фильтром по `culture_id`, отдельный для каждой из 15 культур. Полигоны культур — опциональный AI-слой.

**Климатограф**: единственный «живой» серверный endpoint `/climatograph?lat=&lon=&era=` читает 12 NetCDF/COG в точке через rioxarray и возвращает массивы T/Pr.

**FastAPI** делает минимум: `/chronologies`, `/eras` (legacy), `/climatograph`, точечные выборки растров, раздача PMTiles с HTTP Range, статика `web/`. Плюс два инструмента навигации:

- **Поиск мест** — `GET /places?q=` (локальный индекс `data/processed/search_places.geojson` из `build_search_index`: страны, регионы admin-1, города, физ. объекты NE — мгновенные подсказки по мере ввода) и `GET /places/{id}` (геометрия для подсветки); `GET /geocode?q=`, `/geocode/shape`, `/geocode/reverse` — прокси OSM Nominatim (по Enter / явному действию; районы, любые пункты, контуры, «что здесь сейчас»). Индекс грузится в память при первом запросе — после пересборки нужен рестарт сервера.
- **Линейка** (`web/app.js` § 12) — дуга большого круга считается на фронте; `POST /elevation_profile {points}` только сэмплирует GMTED2010 в готовых точках. В режиме линейки DOM-click/dblclick перехватываются в capture-фазе на `#map`, поэтому обработчики слоёв (попапы, климатограф) защищать не нужно.

**Глобальный bbox** = `pipelines/bbox.py` `BBOX(-180, -60, 180, 85)`. Все pipeline'ы импортируют его. Перенос на другой охват — изменение одной константы + ререн всех pipeline'ов.

## Conventions

- **Никогда не редактировать `catalog/chronologies.yaml` целиком через Write** — добавлять/менять эпохи через `Edit` поэпохно, чтобы не терять параллельные правки.
- **Каталог поселений** (`catalog/settlements/<era>.csv`): обязательны хотя бы одно из `source_short` / `source_full` / `wikidata_qid`. Без источника точка не считается курированной. Текст с запятой (название, `source_full` вида «— М., 2008») — только в кавычках: иначе колонки сдвигаются, `build_pmtiles_vectors` молча пропускает строку или кладёт год в `wikidata_qid`. `wikidata_qid` — голый `Q123`. После правок — `uv run pytest tests/test_settlements_catalog.py`.
- **Поле `data_source`** обязательно в каждой записи каталога. Допустимые значения:
  - `academic` — из академического источника (книга/статья), цитата в `source_short`/`source_full`.
  - `wikidata` — из Wikidata SPARQL по QID, `wikidata_qid` обязателен.
  - `osm` — из OpenStreetMap, `osm_id` обязателен.
  - `natural_earth` — из NE.
  - `ai_synthesized` — описание/атрибут составлен Claude, но координаты/даты — из источника. Дополнительно `description_source: ai_synthesized` если описание Claude.
  - `ai_sketch` — AI-эскиз геометрии (полигоны культур, и т. д.). Обязателен `ai_warning`.
  - `ai_sketch_from_sources` — AI-эскиз с цитатой источника. Обязателен `ai_warning`.
- **Попапы слоёв** — только через `registerClickLayer({group, layers, kind, title, html, swatch?, enabled?})` в `web/app.js`, не через `map.on('click', layerId, …)`: единый диспетчер кликов показывает один попап (радиус 6 px, приоритет точки → линии → полигоны, список при нескольких объектах, «Также здесь» для остальных). `group` уникален — повторная регистрация игнорируется (эскизы при переключении чекбокса не плодят обработчики).
- **AI-сгенерированные объекты** обязаны иметь `derivation` ∈ `{ai_sketch, ai_sketch_from_sources}` и `ai_warning` с явным текстом. В попапе на фронте предупреждение отображается жёлтой плашкой автоматически, если есть это поле.
- **Названия файлов слоёв** в `catalog/cultures/`, `catalog/nomadic/`, `catalog/maritime/`, `catalog/settlements/` следуют паттерну `<era_id>*.<ext>`. Pipeline `build_pmtiles_vectors.py` извлекает `era_id` из имени файла и проставляет в `properties.era_id`.
- **bbox в pipeline'ах** — всегда брать из `pipelines.bbox.BBOX`, не хардкодить координаты в скриптах.
- **Лимиты внешних API**: Wikidata SPARQL делит bbox на 2D-сетку 18×4 (lon×lat) с 1.5 сек паузой; OSM Overpass — 2D-сетка 20°×36° с fallback на 3 зеркала. Не уменьшать паузы.
- **OSM Nominatim** — только через серверный прокси (`_nominatim` в `server/app.py`: лок ≥ 1,1 с между запросами, кэш, User-Agent проекта). Политика запрещает автодополнение — фронт не должен ходить в `/geocode` на каждое нажатие клавиши, только по Enter / клику.

## Sketch sandbox (быстрые исследовательские overlay'и)

Папка **`catalog/sketches/`** — песочница для эфемерных GeoJSON-эскизов, которые **не идут** в `vectors.pmtiles` и не требуют ребилда. Сценарий: пользователь просит «нарисуй ареал сарматов», «покажи известные поселения» — Claude кладёт `*.geojson` в `catalog/sketches/`, оно автоматически появляется чекбоксом в блоке «🧪 Эксперименты» в правой панели. Удаление файла → исчезает из UI. Идеально для временных гипотез, которые ещё не дозрели до курируемого каталога.

**Endpoints**:
- `GET /sketches` → список `[{file, name, description, feature_count}]` (читает корневые ключи `name`/`description` файла, поэтому их полезно прописывать).
- `GET /sketches/{name}` → отдача `*.geojson` файла. Только корневые файлы, без `..`, без подкаталогов.

**Поддерживаемые `properties` фичи** (всё опционально):
- `color` (hex или CSS-цвет) — переопределяет автоцвет из `SKETCH_PALETTE` для этого объекта.
- `name` — заголовок в попапе и подпись (если включён text-layer).
- `description` — основной текст попапа.
- `radius` — для Point, размер точки в пикселях.
- `ai_warning` — жёлтая плашка в попапе («AI-эскиз, проверь по источникам»).
- `source_short` — мелким текстом в попапе.
- `date_start`, `date_end` — годы CE (отрицательные = BCE). Если хотя бы у одной фичи есть оба поля — под чекбоксом sketch'а появляется **слайдер эпох** с шагом 10 лет, фильтрующий видимые фичи по `date_start ≤ year ≤ date_end`. Под слайдером — список активных фич. Удобно для гипотез вида «как менялся ареал X со временем».

**Конвенции**:
- Имя файла: `<тема>_<краткое-описание>.geojson`, например `sarmatian_kurgans_test.geojson`. ASCII, snake_case.
- Корневые ключи `name` / `description` — короткое название для UI и одно-два предложения о том, что в файле.
- Если данные сгенерированы AI — обязателен `ai_warning` в каждой фиче и `derivation: ai_sketch_from_sources` (как в основном каталоге, см. § Conventions).
- Геометрия `Polygon` / `LineString` / `Point` — все обрабатываются автоматически. `MultiPolygon` тоже.
- Лучше класть в одно `FeatureCollection` все объекты одной темы, переключать чекбоксом — целиком. Если темы разные — разные файлы.

**Когда переводить из `sketches/` в курируемый каталог**: когда координаты/даты подтверждены источниками и объекты должны жить «надолго». Тогда — переписать в `catalog/settlements/<era>.csv` или `catalog/cultures/<era>.geojson` с обязательным `data_source`, `source_short` и так далее. Файл из `sketches/` после этого можно удалить (с подтверждением).

## Что нельзя без подтверждения

- Удалять `data/raw/worldclim/*.zip` (нескачиваемые архивы по 4–6 GB, несколько часов на закачку).
- Менять схему `catalog/settlements/*.csv` (от неё зависят все остальные слои и фронтенд).
- Запускать `download_*` pipeline'ы без `run_in_background=true` (они идут часами).

## Архитектурные риски, которые стоит знать

- **OSM Overpass** регулярно отдаёт 504 на больших полосах — скрипт `continue`-ит, часть данных теряется. Если нужно полное покрытие, перезапускать с меньшей сеткой.
- **Wikidata SPARQL** возвращает `EndPointInternalError` / `HTTPError` на полосах с большим объёмом данных. Retry помогает не всегда — палеолитические эпохи дают мало точек, поздние исторические — много с ошибками.
- **Tippecanoe `--drop-densest-as-needed`** выбрасывает точки на низких зумах. В нашем pipeline используется `-r1 --no-feature-limit --no-tile-size-limit` — все объекты сохраняются на всех зумах.
- **MapLibre PMTiles raster** не поддерживает `HEAD`-проверку по умолчанию; в `server/app.py` endpoint `/pmtiles/{name}` явно объявлен через `@app.api_route(... methods=["GET", "HEAD"])`.
