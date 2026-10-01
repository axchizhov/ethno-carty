// ethno-carty frontend: MapLibre + PMTiles + KDE-heatmap по культурам + климатограф

// Палитра по культуре. Если культура не в списке — серый.
const CULTURE_COLORS = {
  // эпоха Б
  east_slavs_rus:    { rgb: '31,120,180',  label: 'Древнерусское государство' },
  scandinavians:     { rgb: '255,190,11',  label: 'Скандинавы' },
  byzantines:        { rgb: '106,61,154',  label: 'Византия' },
  khazars:           { rgb: '230,57,70',   label: 'Хазары' },
  volga_bulgars:     { rgb: '255,127,0',   label: 'Волжские булгары' },
  pechenegs:         { rgb: '251,154,153', label: 'Печенеги' },
  finno_ugric_west:  { rgb: '27,158,119',  label: 'Финно-угры (запад)' },
  finno_ugric_east:  { rgb: '102,166,30',  label: 'Финно-угры (восток)' },
  balts:             { rgb: '178,223,138', label: 'Балты' },
  bulgarians:        { rgb: '140,81,10',   label: 'Болгары' },
  west_slavs:        { rgb: '202,178,214', label: 'Западные славяне' },
  magyars:           { rgb: '217,95,2',    label: 'Мадьяры' },
  samanids:          { rgb: '231,41,138',  label: 'Саманиды' },
  turks_uigurs:      { rgb: '117,112,179', label: 'Тюрки Семиречья' },
  khwarezm:          { rgb: '56,108,176',  label: 'Хорезм' },
  // эпоха bronze (-2500..-800 BCE)
  yamna:             { rgb: '177,89,40',   label: 'Ямная' },
  katakomb:          { rgb: '227,119,194', label: 'Катакомбная' },
  srubna:            { rgb: '199,107,82',  label: 'Срубная' },
  fatyanovo:         { rgb: '127,201,127', label: 'Фатьяновская' },
  abashevo:          { rgb: '253,180,98',  label: 'Абашевская' },
  sintashta:         { rgb: '190,30,30',   label: 'Синташтинско-петровская' },
  andronovo:         { rgb: '230,85,13',   label: 'Андроновская' },
  maykop:            { rgb: '141,90,43',   label: 'Майкопская' },
  kura_araxes:       { rgb: '186,107,148', label: 'Куро-араксская' },
  okunev:            { rgb: '110,80,160',  label: 'Окуневская' },
  karasuk:           { rgb: '90,140,200',  label: 'Карасукская' },
  bmac:              { rgb: '231,41,138',  label: 'БМАК (Маргиана)' },
  hittites:          { rgb: '102,194,165', label: 'Хетты' },
  mycenaean:         { rgb: '141,160,203', label: 'Микены' },
  minoan:            { rgb: '252,141,98',  label: 'Минойцы' },
  shang:             { rgb: '202,178,214', label: 'Шан' },
  harappa:           { rgb: '231,138,195', label: 'Хараппа' },
  aegean:            { rgb: '141,160,203', label: 'Эгейский мир' },
  assyrian_trade:    { rgb: '166,118,29',  label: 'Ассирийская торговая сеть' },
  sumer:             { rgb: '230,171,2',   label: 'Шумер' },
  levant:            { rgb: '166,86,40',   label: 'Левант' },
  hyksos:            { rgb: '215,48,39',   label: 'Гиксосы' },
  egypt:             { rgb: '252,141,98',  label: 'Древний Египет' },
  koban:             { rgb: '128,177,211', label: 'Кобанская' },
  // эпохи scythian + sarmatian (-800..+250)
  scythians:         { rgb: '215,48,39',   label: 'Скифы' },
  sauromatae:        { rgb: '244,109,67',  label: 'Савроматы' },
  scythian_siberia:  { rgb: '253,174,97',  label: 'Скифо-сибирский мир' },
  dyakovo:           { rgb: '102,166,30',  label: 'Дьяковская' },
  gorodets:          { rgb: '127,201,127', label: 'Городецкая' },
  ananyino:          { rgb: '178,223,138', label: 'Ананьинская' },
  achaemenid:        { rgb: '231,41,138',  label: 'Ахеменидская империя' },
  medes:             { rgb: '202,28,38',   label: 'Мидия' },
  assyria:           { rgb: '166,118,29',  label: 'Новоассирийская империя' },
  urartu:            { rgb: '141,90,43',   label: 'Урарту' },
  greeks:            { rgb: '106,61,154',  label: 'Греки' },
  zhou:              { rgb: '252,141,98',  label: 'Чжоу (Китай)' },
  late_scythians:    { rgb: '215,48,39',   label: 'Поздние скифы' },
  sarmatians:        { rgb: '231,41,138',  label: 'Сарматы' },
  zarubintsy:        { rgb: '127,201,127', label: 'Зарубинцы' },
  chernyakhov:       { rgb: '252,141,98',  label: 'Черняхов' },
  bosporan:          { rgb: '106,61,154',  label: 'Боспорское царство' },
  xiongnu:           { rgb: '230,85,13',   label: 'Хунну' },
  kushan:            { rgb: '252,205,229', label: 'Кушаны' },
  parthian:          { rgb: '231,138,195', label: 'Парфия' },
  armenia:           { rgb: '128,177,211', label: 'Великая Армения' },
  roman:             { rgb: '237,28,36',   label: 'Рим' },
  roman_republic:    { rgb: '237,28,36',   label: 'Римская Республика' },
  roman_empire:      { rgb: '215,48,39',   label: 'Римская Империя' },
  nabataean:         { rgb: '215,140,90',  label: 'Набатеи' },
  phoenician:        { rgb: '177,89,40',   label: 'Финикия' },
  han:               { rgb: '252,141,98',  label: 'Хань (Китай)' },
  kangju:            { rgb: '230,85,13',   label: 'Кангюй' },
  usun:              { rgb: '227,119,194', label: 'Усуни' },
  huns:              { rgb: '215,48,39',   label: 'Гунны' },
  aksum:             { rgb: '177,89,40',   label: 'Аксум' },
  meroe:             { rgb: '253,191,111', label: 'Мероэ' },
  babylonia:         { rgb: '230,171,2',   label: 'Вавилония' },
  // эпоха era_a (раннеслав V–VII вв.)
  early_slavic:      { rgb: '31,120,180',  label: 'Раннеслав. (пражско-корчакская)' },
  early_slavic_pen:  { rgb: '127,201,127', label: 'Пеньковская (анты)' },
  early_slavic_kol:  { rgb: '178,223,138', label: 'Колочинская' },
  balto_slavic:      { rgb: '253,180,98',  label: 'Балто-славянская (тушемля)' },
  avars:             { rgb: '215,48,39',   label: 'Авары' },
  great_moravia:     { rgb: '141,160,203', label: 'Великая Моравия' },
  arab_caliphate:    { rgb: '230,171,2',   label: 'Арабский халифат' },
  tang:              { rgb: '252,141,98',  label: 'Тан (Китай)' },
  xianbei:           { rgb: '230,85,13',   label: 'Сяньби' },
  turks:             { rgb: '117,112,179', label: 'Тюркский каганат' },
  uighurs:           { rgb: '141,90,43',   label: 'Уйгуры' },
  finno_ugric_volga: { rgb: '102,166,30',  label: 'Поволжские финно-угры' },
  franks:            { rgb: '202,178,214', label: 'Франки (Каролинги)' },
  // прочие не покрытые
  seima_turbino:     { rgb: '141,90,43',   label: 'Сейминско-Турбинский феномен' },
  tagar:             { rgb: '205,87,33',   label: 'Тагарская' },
  // эпоха muscovy (россия XV–XVII вв.)
  muscovy:           { rgb: '31,120,180',  label: 'Московское царство' },
  vkl_poland:        { rgb: '202,178,214', label: 'Речь Посполитая (ВКЛ)' },
  crimean_khanate:   { rgb: '230,57,70',   label: 'Крымское ханство' },
  kazan_khanate:     { rgb: '255,127,0',   label: 'Казанское ханство' },
  astrakhan_khanate: { rgb: '255,140,50',  label: 'Астраханское ханство' },
  sibirian_khanate:  { rgb: '180,90,30',   label: 'Сибирское ханство' },
  nogai_horde:       { rgb: '251,154,153', label: 'Ногайская Орда' },
  kalmyks:           { rgb: '227,119,194', label: 'Калмыцкое ханство' },
  ottomans:          { rgb: '106,61,154',  label: 'Османская империя' },
  sweden:            { rgb: '255,190,11',  label: 'Швеция' },
  kazakh_juzes:      { rgb: '117,112,179', label: 'Казахские жузы' },
};
const FALLBACK_COLOR = { rgb: '136,136,136', label: '?' };

// Палитры для colorbar — те же что в pipelines/build_pmtiles_raster.py LAYERS.
// 10 stops каждая (matplotlib LinearSegmentedColormap, экспортированы вручную).
const COLORMAPS = {
  RdBu_r:  ['#053061','#2166ac','#4393c3','#92c5de','#d1e5f0','#f7f7f7','#fddbc7','#f4a582','#d6604d','#b2182b','#67001f'],
  YlGnBu:  ['#ffffd9','#edf8b1','#c7e9b4','#7fcdbb','#41b6c4','#1d91c0','#225ea8','#253494','#081d58'],
  viridis: ['#440154','#482878','#3e4989','#31688e','#26828e','#1f9e89','#35b779','#6ece58','#b5de2b','#fde725'],
  magma:   ['#000004','#180f3d','#440f76','#721f81','#9e2f7f','#cd4071','#f1605d','#fd9668','#feca8d','#fcfdbf'],
  inferno: ['#000004','#1b0c41','#4a0c6b','#781c6d','#a52c60','#cf4446','#ed6925','#fb9a06','#f7d13d','#fcffa4'],
  BrBG:    ['#543005','#8c510a','#bf812d','#dfc27d','#f6e8c3','#f5f5f5','#c7eae5','#80cdc1','#35978f','#01665e','#003c30'],
  terrain: ['#003366','#7ad3f7','#94c8b3','#fbf4d4','#c0a16b','#7d4e22','#5c3d1f','#ffffff'],
};

// vmin/vmax/cmap/unit для каждого слоя (синхронно с pipelines/build_pmtiles_raster.py LAYERS).
const LAYER_PALETTES = {
  tavg_01:  { cmap: 'RdBu_r', vmin: -40, vmax: 30,   unit: '°C' },
  tavg_07:  { cmap: 'RdBu_r', vmin: 0,   vmax: 40,   unit: '°C' },
  prec_07:  { cmap: 'YlGnBu', vmin: 0,   vmax: 250,  unit: 'мм' },
  bio_1:    { cmap: 'RdBu_r', vmin: -20, vmax: 30,   unit: '°C' },
  bio_4:    { cmap: 'viridis',vmin: 0,   vmax: 1500, unit: '×100 °C' },
  bio_7:    { cmap: 'viridis',vmin: 5,   vmax: 70,   unit: '°C' },
  bio_12:   { cmap: 'YlGnBu', vmin: 0,   vmax: 3000, unit: 'мм' },
  bio_13:   { cmap: 'YlGnBu', vmin: 0,   vmax: 700,  unit: 'мм' },
  bio_14:   { cmap: 'YlGnBu', vmin: 0,   vmax: 100,  unit: 'мм' },
  bio_15:   { cmap: 'magma',  vmin: 0,   vmax: 200,  unit: 'CV %' },
  veg_days: { cmap: 'viridis',vmin: 0,   vmax: 365,  unit: 'дней' },
  aridity:  { cmap: 'BrBG',   vmin: 0,   vmax: 2,    unit: 'P/PET' },
  elevation:{ cmap: 'terrain',vmin: -500,vmax: 5000, unit: 'м'      },
  slope:    { cmap: 'magma',  vmin: 0,   vmax: 30,   unit: '°'      },
};

// Описания слоёв. Маркированные пункты для быстрого сканирования.
const LAYER_DESCRIPTIONS = {
  none:     'Подложка отключена — видна только базовая геометрия карты.',
  koppen:   'Кеппен-Гейгер, 31 класс (Peel et al. 2007). Тип. пригодности для растительности и хозяйства.\n\n' +
            'Этногр. (хоз.-культ. типы Андрианова / Чебоксарова):\n' +
            '• BSh/BSk — кочевое скотоводство\n' +
            '• Cfb — раннее земледелие и города\n' +
            '• Dfb/Dfc — лес. хозяйство, оленеводство\n' +
            '• Af/Am — собирательство, подсечно-огневое',
  bio_1:    'Среднегодовая T (°C). Базовый уровень тепла.\n\n' +
            'Социол.:\n' +
            '• < −5 °C — пояс выживания (запасы, зимовья)\n' +
            '• 5–15 °C — оптимум цивилизаций (Среди­земн., Сев. Китай)\n' +
            '• > 25 °C — тропики, иная демография',
  tavg_01:  'T января (°C). Зимний экстремум.\n\n' +
            'Этногр.:\n' +
            '• < −30 °C — обязат. зимовки, летники (Сев. народы)\n' +
            '• −20 °C — порог стационарного скотоводства\n' +
            '• > +5 °C — круглогодичное земледелие',
  tavg_07:  'T июля (°C). Летняя кульминация.\n\n' +
            'Этногр.:\n' +
            '• < 12 °C — лимит даже скороспелых зерновых\n' +
            '• 15–20 °C — северные хлеба (рожь, ячмень, овёс)\n' +
            '• 20–25 °C — пшеница и виноград\n' +
            '• > 30 °C — тепловой стресс, ночные работы',
  bio_7:    'Годовой размах T (°C, max − min). Континентальность.\n\n' +
            'Этногр.:\n' +
            '• до 15 °C — морские / тропические (Полинезия, Япония, Атлантика)\n' +
            '• 30–50 °C — переходно-конт. (Русь, Анатолия)\n' +
            '• > 55 °C — резко-конт. (Якутия, Казахстан): сезонный зимник/летник',
  bio_12:   'Годовая сумма осадков (мм). Общая увлажнённость.\n\n' +
            'Социол.:\n' +
            '• < 250 мм — кочевье, рискованное земледелие\n' +
            '• 250–500 мм — богара на чернозёмах (Понтика, Канзас)\n' +
            '• 500–1000 мм — устойчивое земледелие\n' +
            '• > 1500 мм — тропич. рисосеящие ирригац. общества',
  prec_07:  'P июля (мм). Главный месяц вегетации в Сев. полушарии.\n\n' +
            'Этногр.:\n' +
            '• летне-влажные континентальные → рожь, пшеница без полива\n' +
            '• летне-сухие средиземноморские → ирригация, виноград, олива',
  bio_13:   'P самого влажного месяца (мм). Пик дождей / муссона.',
  bio_14:   'P самого сухого месяца (мм). Длительность засухи.\n\n' +
            'Этногр.:\n' +
            '• 0 мм — выраж. сухой сезон, муссонные общества (Индия, Зап. Африка)\n' +
            '• > 30 мм — равномерные осадки, нет миграц. цикла',
  bio_15:   'Сезонность P (CV, %). Высокий → выраж. сухой и влажный сезоны.\n\n' +
            'Этногр.:\n' +
            '• высокая → муссон, рисоводство в дельте, коллект. ирригация\n' +
            '• низкая → равномерное хоз-во без сезонных миграций',
  veg_days: 'Длина вегетац. периода (дней с T>5 °C).\n\n' +
            'Этногр.:\n' +
            '• < 120 — олений пояс, охота, очаговое скотоводство\n' +
            '• 120–180 — северные зерновые\n' +
            '• 180–240 — устойч. крестьянские общества\n' +
            '• > 240 — двойной урожай в год',
  aridity:  'Индекс аридности P/PET (Торнтуэйт).\n\n' +
            'Этногр./социол.:\n' +
            '• < 0.5 — кочевые / оазисные общества\n' +
            '• 0.5–1 — граница кочевых и оседлых (Вел. кит. стена, Понт. лимес)\n' +
            '• > 1 — стабильное земледелие, города',
  elevation:'Высота над ур. моря (GMTED2010 30″).\n\n' +
            'Этногр.:\n' +
            '• > 2500 м — горная адаптация, террасы, спец. животноводство\n' +
            '• 800–2500 м — пограничные убежища (Кавказ, Балканы, Альпы)\n' +
            '• < 800 м — плотные земледельч. популяции',
  slope:    'Крутизна склона (°), из GMTED2010.\n\n' +
            'Этногр.:\n' +
            '• > 15° — пастбища или лес, не пашня\n' +
            '• 5–15° — пахота с эрозией, нужны террасы\n' +
            '• < 5° — основа пахотных хозяйств',
  soiltype: 'Тип почвы по WRB (ISRIC SoilGrids 2017, 250m). 32 класса.\n\n' +
            'Этногр.:\n' +
            '• чернозёмы — «хлебный пояс» (Понтика, Вел. равнины, Пампа)\n' +
            '• подзолы — лимит на двупольную, нужны удобрения\n' +
            '• ферральсоли — латеритный пояс, быстрое выщелачивание\n' +
            '• глеесоли / торфы — болотистые убежища (Полесье, Финляндия)',
  biomes:   'RESOLVE Ecoregions 2017, биомы Olson 2001 (14 классов; Dinerstein et al. 2017).\n\n' +
            'Этногр. (базовая среда):\n' +
            '• саванны → скотоводство\n' +
            '• тайга → охота-собират., пушной промысел\n' +
            '• степь → кочевое лошадное скотоводство\n' +
            '• широколиств. леса → земледелие\n\n' +
            'Murdock Atlas хорошо проецируется на биомы.',
  ethnic:   'Geo-EPR-2021 (ETH Zürich; Cederman, Wimmer, Min 2010). Политически релевантные этнич. группы 1946+.\n\n' +
            'Социол.:\n' +
            '• ключ. количеств. инструмент в исследованиях этнополит. конфликтов и распада многонац. государств\n' +
            '• статусы EPR: monopoly / dominant / senior / junior / powerless / discriminated\n' +
            '• применим только к XX–XXI вв.',
  paleo_biomes: 'Beyer 2020 палеобиомы (BIOME4, 28 классов). Реконструкция растительности за последние 22 kyr с шагом ~1000 лет.\n' +
            'Источник: Beyer R., Krapp M., Manica A. 2020, Sci. Data 7:236; CC-BY 4.0.\n\n' +
            'Этногр.:\n' +
            '• сдвиг тайги/тундры на юг в LGM объясняет, где жили мамонтовые охотники\n' +
            '• рефугиумы умеренных лесов в LGM (Балканы, Кавказ, Альпы) — важны для филогеографии видов и людей\n' +
            '• появление лесов в голоцене (Cfb, Dfb) — основа неолитизации Европы\n' +
            '• сахельские саванны 6 kyr BP были влажнее → Зелёный Сахара',
};

function colorOf(cultureId) {
  return (CULTURE_COLORS[cultureId] || FALLBACK_COLOR);
}

// 1. PMTiles protocol для MapLibre
const protocol = new pmtiles.Protocol();
maplibregl.addProtocol('pmtiles', protocol.tile);

// 2. Карта
const map = new maplibregl.Map({
  container: 'map',
  style: './style.json',
  center: [40, 58],
  zoom: 3.5,
  maxZoom: 18,
  minZoom: 1,
  hash: true,
});
map.addControl(new maplibregl.NavigationControl(), 'top-right');
map.addControl(new maplibregl.ScaleControl(), 'bottom-left');
// Стрелки клавиатуры используются для переключения эпох, не для панорамирования карты.
map.keyboard.disable();

// 3. Состояние UI
let currentEra = 'kievan_rus';   // в russia-хронологии
let currentLayer = 'bio_1';      // активная переменная для bgLayer ∈ {climate, paleo}
let bgLayer = 'none';            // none | climate | paleo | biomes | hyde | ethnic
let currentChronology = 'russia';
let chronologies = [];
let eras = [];
// По умолчанию культурный слой выключен — пользователь открывает блок
// «Народы и культуры эпохи» и нажимает «Все» / выбирает культуры явно.
const enabledCultures = new Set();
let aiPolygonsVisible = false;
let nomadicVisible = false;
let maritimeVisible = false;
let geographyVisible = true;
let geographyClickable = false;
let bordersVisible = false;
let osmHistoricVisible = false;
let mineralsVisible = false;
let murdockVisible = false;
let murdockSubsVisible = false;
let glottologVisible = false;

const SUBS_RU = {
  agriculture: 'земледелие',
  animal_husbandry: 'скотоводство',
  fishing: 'рыболовство',
  hunting: 'охота',
  gathering: 'собирательство',
};
const SUBS_BIN_LABEL = ['0–5%', '6–15%', '16–25%', '26–35%', '36–45%', '46–55%', '56–65%', '66–75%', '76–85%', '86–100%'];
let paleoSyncEra = true;
let paleoYearCe = 1990;
let timeAxis = [];  // загружается с /time_axis
let hydeVar = 'popd';
let hydeYearIdx = 8;       // индекс в HYDE_YEARS (8 = 2000 CE по умолчанию)
let hydeSyncEra = true;    // снимается, когда пользователь двигает слайдер вручную
let beyerYearCe = 1990;    // активный year_ce для Beyer-палеобиомов
let beyerSyncEra = true;
// Переменные, валидные для палео-подложки.
// koppen — отдельный pmtiles 'koppen_paleo_<year>.pmtiles' (Кеппен, рассчит. из tas/pr).
// bio_*  — pmtiles 'bio_X_paleo_<year>.pmtiles'.
const PALEO_VARS = new Set(['koppen', 'bio_1', 'bio_4', 'bio_12', 'bio_15']);
// Все климатические переменные — порядок задаёт валидность для bgLayer='climate'.
const CLIMATE_VARS = [
  'koppen',
  'bio_1', 'tavg_01', 'tavg_07', 'bio_7',
  'bio_12', 'prec_07', 'bio_13', 'bio_14', 'bio_15',
  'veg_days', 'aridity',
  'elevation', 'slope',
  'soiltype',
];

// Порядок чипов в block 1 для навигации ↑↓ — соответствует визуальному порядку.
// Палео/HYDE — отдельные radio в block 2, не попадают в стрелочный цикл.
const BG_CHIP_ORDER = [
  { bg: 'none' },
  { bg: 'climate', var: 'koppen' },
  { bg: 'biomes' },
  { bg: 'ethnic' },
  { bg: 'climate', var: 'bio_1' },
  { bg: 'climate', var: 'tavg_01' },
  { bg: 'climate', var: 'tavg_07' },
  { bg: 'climate', var: 'bio_7' },
  { bg: 'climate', var: 'bio_12' },
  { bg: 'climate', var: 'prec_07' },
  { bg: 'climate', var: 'bio_13' },
  { bg: 'climate', var: 'bio_14' },
  { bg: 'climate', var: 'bio_15' },
  { bg: 'climate', var: 'veg_days' },
  { bg: 'climate', var: 'aridity' },
  { bg: 'climate', var: 'elevation' },
  { bg: 'climate', var: 'slope' },
  { bg: 'climate', var: 'soiltype' },
];

// HYDE 3.3 годы и формат имён файлов: hyde_<var>_<label>.pmtiles
const HYDE_YEARS = [
  { year: -10000, label: '10000BC' },
  { year: -3000,  label: '3000BC'  },
  { year: -1000,  label: '1000BC'  },
  { year: 0,      label: '0AD'     },
  { year: 1000,   label: '1000AD'  },
  { year: 1500,   label: '1500AD'  },
  { year: 1700,   label: '1700AD'  },
  { year: 1900,   label: '1900AD'  },
  { year: 2000,   label: '2000AD'  },
];

function nearestHydeIdx() {
  const e = eras.find(x => x.id === currentEra);
  if (!e) return HYDE_YEARS.length - 1;
  const mid = ((e.date_start ?? 0) + (e.date_end ?? 0)) / 2;
  return _nearestHydeIdxToYear(mid);
}

function _nearestHydeIdxToYear(year_ce) {
  let best = 0;
  let bestDist = Math.abs(year_ce - HYDE_YEARS[0].year);
  for (let i = 1; i < HYDE_YEARS.length; i++) {
    const d = Math.abs(year_ce - HYDE_YEARS[i].year);
    if (d < bestDist) { best = i; bestDist = d; }
  }
  return best;
}

// Какую HYDE-метку использовать для исторического контекста в правой панели.
// При bgLayer='hyde' — слайдер HYDE; иначе — ближайшая к палео-году.
function activeHydeLabel() {
  if (bgLayer === 'hyde') return HYDE_YEARS[hydeYearIdx].label;
  const idx = _nearestHydeIdxToYear(paleoYearCe);
  return HYDE_YEARS[idx].label;
}

function formatHydeYear(year) {
  return year < 0 ? `${-year} BCE` : `${year} CE`;
}

function applyHydeLayer() {
  const layerId = 'hyde-overlay';
  const sourceId = 'hyde-source';
  if (map.getLayer(layerId)) map.removeLayer(layerId);
  if (map.getSource(sourceId)) map.removeSource(sourceId);
  if (bgLayer !== 'hyde') return;
  const yr = HYDE_YEARS[hydeYearIdx] ?? HYDE_YEARS[HYDE_YEARS.length - 1];
  const pmtilesName = `hyde_${hydeVar}_${yr.label}.pmtiles`;
  const yrInfo = document.getElementById('hyde-year-info');
  if (yrInfo) yrInfo.textContent =
    formatHydeYear(yr.year) + (hydeSyncEra ? ' (ближайший к эпохе)' : '');
  map.addSource(sourceId, {
    type: 'raster',
    url: `pmtiles:///pmtiles/${pmtilesName}`,
    tileSize: 256,
  });
  // Подложить под точки поселений и над климатом, чтобы было читаемо.
  const beforeLayer = map.getLayer('settlements') ? 'settlements' : null;
  map.addLayer({
    id: layerId,
    type: 'raster',
    source: sourceId,
    paint: { 'raster-opacity': 0.65 },
  }, beforeLayer);
}

// Beyer 2020 палеобиомы (BIOME4) — растровая подложка по выбранному year_ce.
function applyBeyerLayer() {
  const layerId = 'beyer-overlay';
  const sourceId = 'beyer-source';
  if (map.getLayer(layerId)) map.removeLayer(layerId);
  if (map.getSource(sourceId)) map.removeSource(sourceId);
  if (bgLayer !== 'paleo_biomes') return;
  const pmtilesName = `biomes_beyer_${beyerYearCe}.pmtiles`;
  map.addSource(sourceId, {
    type: 'raster',
    url: `pmtiles:///pmtiles/${pmtilesName}`,
    tileSize: 256,
  });
  const beforeLayer = map.getLayer('settlements') ? 'settlements' : null;
  map.addLayer({
    id: layerId,
    type: 'raster',
    source: sourceId,
    paint: { 'raster-opacity': 0.55 },
  }, beforeLayer);
}

const GEOGRAPHY_CLICK_LAYERS = [
  'geography-rivers-hit',
  'geography-rivers',
  'geography-lakes',
  'geography-cities',
  'geography-marine',
  'geography-mountain',
  'geography-desert',
  'geography-plateau',
  'geography-lowland',
  'geography-tundra',
];

const GEO_TYPE_LABELS = {
  river:    'Река',
  lake:     'Озеро',
  city:     'Современный город',
  marine:   'Море / залив / пролив',
  mountain: 'Горы',
  desert:   'Пустыня',
  plateau:  'Плоскогорье',
  lowland:  'Низменность / равнина / долина',
  tundra:   'Тундра',
  peninsula: 'Полуостров / мыс',
  island:   'Остров',
  coast:    'Побережье',
  geoarea:  'Геоисторическая область',
};

const NOMADIC_LAYERS = [
  'nomadic-summer',
  'nomadic-summer-outline',
  'nomadic-winter',
  'nomadic-winter-outline',
  'nomadic-seasonal-route',
  'nomadic-directional-route',
  'nomadic-directional-arrows',
];

const MARITIME_LAYERS = ['maritime-route', 'maritime-arrows'];

const MARITIME_LABELS = {
  trade_route:  '⚓ торговый путь',
  colonization: '🏛 колонизация',
  exploration:  '🧭 разведка / открытие',
  raid:         '⚔ набеги',
  military:     '🛡 военный',
};

const eraSelect = document.getElementById('era-select');
const chronologySelect = document.getElementById('chronology-select');
const chronologyDesc = document.getElementById('chronology-desc');
const eraDesc = document.getElementById('era-desc');
const eraDates = document.getElementById('era-dates');
const cultureList = document.getElementById('culture-list');
const showAiPolygons = document.getElementById('show-ai-polygons');
const showNomadic = document.getElementById('show-nomadic');
const showMaritime = document.getElementById('show-maritime');
const showGeography = document.getElementById('show-geography');
const geoClickable = document.getElementById('geo-clickable');
const showBorders = document.getElementById('show-borders');
const showOsmHistoric = document.getElementById('show-osm-historic');
const showRoads = document.getElementById('show-roads');
const showSatellite = document.getElementById('show-satellite');
const showMinerals = document.getElementById('show-minerals');
const showMurdock = document.getElementById('show-murdock');
const showMurdockSubs = document.getElementById('show-murdock-subs');
const showGlottolog = document.getElementById('show-glottolog');

// 4. Загрузка хронологий и эпох с бэкенда
async function loadChronologies() {
  try {
    const res = await fetch('/chronologies');
    chronologies = await res.json();
  } catch {
    chronologies = [];
  }
  chronologySelect.innerHTML = '';
  for (const c of chronologies) {
    const opt = document.createElement('option');
    opt.value = c.id;
    opt.textContent = c.name_ru;
    if (c.id === currentChronology) opt.selected = true;
    chronologySelect.appendChild(opt);
  }
  rebuildEraSelect();
}

function rebuildEraSelect() {
  const c = chronologies.find(x => x.id === currentChronology);
  if (!c) {
    eras = [];
    chronologyDesc.textContent = '';
    return;
  }
  eras = c.eras || [];
  chronologyDesc.textContent = c.description_ru || '';
  // Если текущая эпоха не в новой хронологии — берём первую "историческую" (date_start ≥ 0).
  if (!eras.find(e => e.id === currentEra)) {
    const hist = eras.find(e => (e.date_start ?? 0) >= 0) || eras[0];
    if (hist) currentEra = hist.id;
  }
  eraSelect.innerHTML = '';
  for (const e of eras) {
    const opt = document.createElement('option');
    opt.value = e.id;
    opt.textContent = e.name_ru;
    if (e.id === currentEra) opt.selected = true;
    eraSelect.appendChild(opt);
  }
  updateEraDesc();
}

async function loadTimeAxis() {
  try {
    const res = await fetch('/time_axis');
    timeAxis = await res.json();
  } catch {
    timeAxis = [];
  }
  // Заполняем datalist
  const dl = document.getElementById('paleo-stops');
  if (dl) {
    dl.innerHTML = '';
    timeAxis.forEach((stop, i) => {
      const opt = document.createElement('option');
      opt.value = i;
      opt.label = stop.label;
      dl.appendChild(opt);
    });
  }
  const slider = document.getElementById('paleo-slider');
  if (slider) {
    slider.max = String(Math.max(timeAxis.length - 1, 0));
    slider.value = String(timeAxis.length - 1);
  }
  const bSlider = document.getElementById('beyer-slider');
  if (bSlider) {
    bSlider.max = String(Math.max(timeAxis.length - 1, 0));
    bSlider.value = String(timeAxis.length - 1);
  }
  updatePaleoYearLabel();
  if (typeof updateBeyerYearLabel === 'function') updateBeyerYearLabel();
}

function updatePaleoYearLabel() {
  const slider = document.getElementById('paleo-slider');
  const label = document.getElementById('paleo-year-label');
  const status = document.getElementById('paleo-data-status');
  if (!slider || !timeAxis.length) return;
  const idx = +slider.value;
  const stop = timeAxis[idx];
  if (!stop) return;
  paleoYearCe = stop.year_ce;
  if (label) label.textContent = stop.label + (stop.year_ce === 1990 ? ' (= WorldClim)' : '');
  if (status) {
    status.textContent = stop.has_data || stop.year_ce === 1990
      ? '✓ данные доступны'
      : '⚠ данные не скачаны (см. backfill CHELSA-TraCE21k)';
    status.style.color = stop.has_data || stop.year_ce === 1990 ? '#b6e8b6' : '#ffbe0b';
  }
}

function paleoNearestForEra() {
  // year_ce центра эпохи: midpoint of date_start..date_end в era.
  const e = eras.find(x => x.id === currentEra);
  if (!e) return null;
  const mid = ((e.date_start ?? 0) + (e.date_end ?? 0)) / 2;
  if (!timeAxis.length) return null;
  let best = 0;
  let bestDist = Math.abs(mid - timeAxis[0].year_ce);
  for (let i = 1; i < timeAxis.length; i++) {
    const d = Math.abs(mid - timeAxis[i].year_ce);
    if (d < bestDist) { best = i; bestDist = d; }
  }
  return best;
}

function formatYear(y) {
  if (y < 0) return `${-y} BCE`;
  return `${y} CE`;
}

function updateEraDesc() {
  const e = eras.find(x => x.id === currentEra);
  if (!e) return;
  eraDesc.textContent = e.description_ru || '';
  eraDates.innerHTML = `<strong>${formatYear(e.date_start)} — ${formatYear(e.date_end)}</strong>`;
}

// 5. Heatmap-слои на каждую культуру
function addHeatmapLayers() {
  const eraFilter = eraIntersectionFilter();
  // beforeId: вставляем heatmap'ы под слой settlements, чтобы точки были сверху
  for (const [cultureId, info] of Object.entries(CULTURE_COLORS)) {
    const layerId = `heat-${cultureId}`;
    if (map.getLayer(layerId)) continue;
    map.addLayer({
      id: layerId,
      type: 'heatmap',
      source: 'vectors',
      'source-layer': 'settlements',
      filter: ['all', ['==', ['get', 'culture_id'], cultureId], eraFilter],
      paint: {
        'heatmap-weight': 1,
        'heatmap-intensity': ['interpolate', ['linear'], ['zoom'], 0, 1, 9, 3],
        'heatmap-color': [
          'interpolate', ['linear'], ['heatmap-density'],
          0,   `rgba(${info.rgb}, 0)`,
          0.2, `rgba(${info.rgb}, 0.30)`,
          0.5, `rgba(${info.rgb}, 0.55)`,
          1.0, `rgba(${info.rgb}, 0.85)`
        ],
        'heatmap-radius': ['interpolate', ['linear'], ['zoom'], 0, 25, 9, 70],
        'heatmap-opacity': 0.65,
      },
    }, 'settlements');
  }
}

let strictDating = false;
let overlapOpacity = true;

// Доля пересечения интервала фичи с интервалом эпохи: 0 (нет общих точек)
// до 1 (фича полностью внутри эпохи или эпоха внутри фичи).
function overlapFractionExpr(eraStart, eraEnd) {
  return ['let',
    'os', ['max', ['to-number', ['get', 'date_start']], eraStart],
    'oe', ['min', ['to-number', ['get', 'date_end']],   eraEnd],
    'd',  ['max', ['-', ['to-number', ['get', 'date_end']], ['to-number', ['get', 'date_start']]], 1],
    ['/', ['max', ['-', ['var', 'oe'], ['var', 'os']], 0], ['var', 'd']],
  ];
}

function settlementOpacityExpr() {
  if (!overlapOpacity) return 0.95;
  const e = eras.find(x => x.id === currentEra);
  if (!e) return 0.95;
  // Точки с era_id-compat (era_b) — полная opacity (нет дат для оценки).
  // Иначе — интерполяция: fraction 0 → 0.30, 1 → 0.95.
  return ['case',
    ['!', ['all', ['has', 'date_start'], ['has', 'date_end']]], 0.95,
    ['interpolate', ['linear'], overlapFractionExpr(e.date_start, e.date_end),
      0, 0.30,
      1, 0.95,
    ],
  ];
}

function eraIntersectionFilter() {
  const e = eras.find(x => x.id === currentEra);
  if (!e) return ['literal', true];
  // era_id_compat позволяет старым каталогам (era_id=era_b) попадать в эпоху
  // без проверки дат — для backward-compat курированных файлов.
  const compatList = e.era_id_compat || [];
  const eraIdMatch = ['in', ['get', 'era_id'], ['literal', [e.id, ...compatList]]];
  // Строгая датировка: оба конца интервала фичи внутри эпохи.
  // Слабая (default): любое пересечение.
  const dateMatch = strictDating ? [
    'all',
    ['has', 'date_start'],
    ['has', 'date_end'],
    ['>=', ['to-number', ['get', 'date_start']], e.date_start],
    ['<=', ['to-number', ['get', 'date_end']],   e.date_end],
  ] : [
    'all',
    ['has', 'date_start'],
    ['has', 'date_end'],
    ['<=', ['to-number', ['get', 'date_start']], e.date_end],
    ['>=', ['to-number', ['get', 'date_end']],   e.date_start],
  ];
  return ['any', eraIdMatch, dateMatch];
}

// 6. Применение фильтров после смены эпохи / культур
function applyFilters() {
  const eraFilter = eraIntersectionFilter();
  for (const cultureId of Object.keys(CULTURE_COLORS)) {
    const layerId = `heat-${cultureId}`;
    if (!map.getLayer(layerId)) continue;
    const visible = enabledCultures.has(cultureId);
    map.setLayoutProperty(layerId, 'visibility', visible ? 'visible' : 'none');
    map.setFilter(layerId, ['all', ['==', ['get', 'culture_id'], cultureId], eraFilter]);
  }
  // Точки поселений — фильтруем по эпохе и по выбранным культурам.
  const cultureSetFilter = ['in', ['get', 'culture_id'], ['literal', [...enabledCultures]]];
  if (map.getLayer('settlements')) {
    map.setFilter('settlements', ['all', eraFilter, cultureSetFilter]);
    map.setFilter('settlements-labels', ['all', eraFilter, cultureSetFilter]);
    // Прозрачность по доле пересечения с эпохой
    try {
      map.setPaintProperty('settlements', 'circle-opacity', settlementOpacityExpr());
    } catch (e) { /* expression может не сработать на пустых данных */ }
    // Раскраска кружков по культуре
    map.setPaintProperty('settlements', 'circle-color',
      ['match', ['get', 'culture_id'],
        ...Object.entries(CULTURE_COLORS).flatMap(([k, v]) => [k, `rgb(${v.rgb})`]),
        '#888'
      ]
    );
  }
  // AI-полигоны
  if (map.getLayer('ai-polygon-fill')) {
    map.setFilter('ai-polygon-fill', eraFilter);
    map.setFilter('ai-polygon-outline', eraFilter);
    const v = aiPolygonsVisible ? 'visible' : 'none';
    map.setLayoutProperty('ai-polygon-fill', 'visibility', v);
    map.setLayoutProperty('ai-polygon-outline', 'visibility', v);
  }
  // Кочевые маршруты: для каждого подслоя свой тип объекта (nomadic_layer);
  // плюс общий фильтр по эпохе и по выбранным культурам.
  const nomadicCultureFilter = ['in', ['get', 'culture_id'], ['literal', [...enabledCultures]]];
  const NOMADIC_LAYER_TYPE = {
    'nomadic-summer': 'summer_pasture',
    'nomadic-summer-outline': 'summer_pasture',
    'nomadic-winter': 'winter_pasture',
    'nomadic-winter-outline': 'winter_pasture',
    'nomadic-seasonal-route': 'seasonal_route',
    'nomadic-directional-route': 'directional_route',
    'nomadic-directional-arrows': 'directional_route',
  };
  for (const layerId of NOMADIC_LAYERS) {
    if (!map.getLayer(layerId)) continue;
    const typeFilter = ['==', ['get', 'nomadic_layer'], NOMADIC_LAYER_TYPE[layerId]];
    map.setFilter(layerId, ['all', typeFilter, eraFilter, nomadicCultureFilter]);
    map.setLayoutProperty(layerId, 'visibility', nomadicVisible ? 'visible' : 'none');
  }
  // Морские пути: только по фильтру эпохи (без культурного фильтра).
  for (const layerId of MARITIME_LAYERS) {
    if (!map.getLayer(layerId)) continue;
    map.setFilter(layerId, eraFilter);
    map.setLayoutProperty(layerId, 'visibility', maritimeVisible ? 'visible' : 'none');
  }
  // Слой современной географии
  const geoLayers = [
    'geography-marine',
    'geography-mountain', 'geography-mountain-outline',
    'geography-desert', 'geography-plateau',
    'geography-lowland', 'geography-lowland-outline',
    'geography-tundra',
    'geography-physical-labels',
    'geography-lakes',
    'geography-rivers', 'geography-rivers-hit', 'geography-river-arrows', 'geography-river-labels',
    'geography-cities', 'geography-city-labels',
  ];
  for (const lid of geoLayers) {
    if (!map.getLayer(lid)) continue;
    map.setLayoutProperty(lid, 'visibility', geographyVisible ? 'visible' : 'none');
  }
}

// 7. Список культур в боковой панели (чекбоксы с цветными метками)
function buildCultureList() {
  cultureList.innerHTML = '';
  for (const [cid, info] of Object.entries(CULTURE_COLORS)) {
    const id = `cb-${cid}`;
    const row = document.createElement('label');
    row.className = 'culture-row';
    row.innerHTML = `
      <input type="checkbox" id="${id}" ${enabledCultures.has(cid) ? 'checked' : ''}>
      <span class="swatch" style="background:rgb(${info.rgb})"></span>
      <span>${info.label}</span>
    `;
    row.querySelector('input').addEventListener('change', (e) => {
      if (e.target.checked) enabledCultures.add(cid);
      else enabledCultures.delete(cid);
      applyFilters();
    });
    cultureList.appendChild(row);
  }
}

function setAllCultures(enabled) {
  enabledCultures.clear();
  if (enabled) for (const cid of Object.keys(CULTURE_COLORS)) enabledCultures.add(cid);
  for (const cid of Object.keys(CULTURE_COLORS)) {
    const cb = document.getElementById(`cb-${cid}`);
    if (cb) cb.checked = enabled;
  }
  applyFilters();
}

document.getElementById('cultures-all').addEventListener('click', () => setAllCultures(true));
document.getElementById('cultures-none').addEventListener('click', () => setAllCultures(false));

// 8. Климатический слой (climate / paleo подложки).
// Pending counter — несколько вызовов могут перекрываться, индикатор гасим
// только когда все завершились.
let _climatePending = 0;
async function applyClimateLayer() {
  const layerId = 'climate-overlay';
  const sourceId = 'climate-source';
  const status = document.getElementById('layer-status');
  if (map.getLayer(layerId)) map.removeLayer(layerId);
  if (map.getSource(sourceId)) map.removeSource(sourceId);
  if (bgLayer !== 'climate' && bgLayer !== 'paleo') {
    if (status && _climatePending === 0) status.style.display = 'none';
    return;
  }
  // Покажем «загружаю» сразу — fetch HEAD занимает 50–500 мс.
  _climatePending++;
  if (status) {
    status.textContent = '… загружаю';
    status.className = 'layer-status checking';
    status.style.display = 'block';
  }
  // Палео-подложка: ищем <var>_paleo_<year_ce>.pmtiles. Иначе fallback на современный.
  let pmtilesName = `${currentLayer}.pmtiles`;
  if (bgLayer === 'paleo' && paleoYearCe !== 1990 && PALEO_VARS.has(currentLayer)) {
    const paleoCandidate = `${currentLayer}_paleo_${paleoYearCe}.pmtiles`;
    try {
      const rp = await fetch(`/pmtiles/${paleoCandidate}`, { method: 'HEAD' });
      if (rp.ok) pmtilesName = paleoCandidate;
    } catch {}
  }
  try {
    const r = await fetch(`/pmtiles/${pmtilesName}`, { method: 'HEAD' });
    if (!r.ok) {
      if (status) {
        status.textContent = `⚠ ${pmtilesName} ещё не построен`;
        status.className = 'layer-status missing';
        status.style.display = 'block';
      }
      return;
    }
    map.addSource(sourceId, {
      type: 'raster',
      url: `pmtiles:///pmtiles/${pmtilesName}`,
      tileSize: 256,
    });
    const beforeLayer = map.getLayer('ai-polygon-fill') ? 'ai-polygon-fill' : 'settlements';
    map.addLayer({
      id: layerId,
      type: 'raster',
      source: sourceId,
      paint: { 'raster-opacity': 0.50 },
    }, beforeLayer);
    if (status) status.style.display = 'none';
  } catch (err) {
    if (status) {
      status.textContent = '⚠ сервер не отвечает';
      status.className = 'layer-status missing';
      status.style.display = 'block';
    }
  } finally {
    _climatePending--;
  }
}

// Применить bgLayer. Климат / биомы / этногруппы / нет — чипы в bg-sub-climate
// (всегда видим). Палео / HYDE — radio в block 2; sub-блоки появляются при выборе.
function applyBgLayer() {
  // 1. Block 2 sub-блоки переключаются по bgLayer; bg-sub-climate всегда видим.
  const subPaleo = document.getElementById('bg-sub-paleo');
  const subBeyer = document.getElementById('bg-sub-paleo_biomes');
  const subHyde = document.getElementById('bg-sub-hyde');
  if (subPaleo) subPaleo.style.display = (bgLayer === 'paleo') ? 'block' : 'none';
  if (subBeyer) subBeyer.style.display = (bgLayer === 'paleo_biomes') ? 'block' : 'none';
  if (subHyde) subHyde.style.display = (bgLayer === 'hyde') ? 'block' : 'none';

  // 2. Внутри bg-sub-climate показать ровно одну легенду / описание.
  const koppenLegend = document.getElementById('koppen-legend');
  const biomesLegend = document.getElementById('biomes-legend');
  const ethnicLegend = document.getElementById('ethnic-legend');
  const layerDesc = document.getElementById('layer-desc');
  const layerColorbar = document.getElementById('layer-colorbar');
  if (koppenLegend) koppenLegend.style.display =
    ((bgLayer === 'climate' || bgLayer === 'paleo') && currentLayer === 'koppen') ? 'block' : 'none';
  if (biomesLegend) biomesLegend.style.display = (bgLayer === 'biomes') ? 'block' : 'none';
  if (ethnicLegend) ethnicLegend.style.display = (bgLayer === 'ethnic') ? 'block' : 'none';
  if (layerDesc) layerDesc.style.display =
    ['climate', 'biomes', 'ethnic'].includes(bgLayer) ? 'block' : 'none';
  if (layerColorbar) layerColorbar.style.display =
    (bgLayer === 'climate' && currentLayer !== 'koppen' && currentLayer !== 'soiltype') ? 'block' : 'none';

  // 3. Векторные fill (биомы / GeoEPR) — visibility
  if (map.getLayer('biomes-fill')) {
    map.setLayoutProperty('biomes-fill', 'visibility',
      bgLayer === 'biomes' ? 'visible' : 'none');
  }
  if (map.getLayer('ethnic-groups-fill')) {
    map.setLayoutProperty('ethnic-groups-fill', 'visibility',
      bgLayer === 'ethnic' ? 'visible' : 'none');
  }

  // 4. Растровые подложки — apply* сами знают bgLayer.
  applyClimateLayer();
  applyHydeLayer();
  applyBeyerLayer();

  // 5. Активные чипы
  updateChipActive();
}

function updateChipActive() {
  document.querySelectorAll('.climate-chip').forEach(b => {
    b.classList.toggle('active', bgLayer === 'climate' && b.dataset.var === currentLayer);
  });
  document.querySelectorAll('.category-chip').forEach(b => {
    b.classList.toggle('active', bgLayer === b.dataset.bg);
  });
  document.querySelectorAll('.paleo-chip').forEach(b => {
    b.classList.toggle('active', bgLayer === 'paleo' && b.dataset.var === currentLayer);
  });
  document.querySelectorAll('.hyde-chip').forEach(b => {
    b.classList.toggle('active', bgLayer === 'hyde' && b.dataset.var === hydeVar);
  });
}

eraSelect.addEventListener('change', () => {
  currentEra = eraSelect.value;
  updateEraDesc();
  applyFilters();
  if (bgLayer === 'hyde' && hydeSyncEra) {
    hydeYearIdx = nearestHydeIdx();
    const slider = document.getElementById('hyde-slider');
    if (slider) slider.value = String(hydeYearIdx);
  }
  if (bgLayer === 'hyde') applyHydeLayer();
  if (bgLayer === 'paleo' && paleoSyncEra) {
    const idx = paleoNearestForEra();
    if (idx != null) {
      const slider = document.getElementById('paleo-slider');
      if (slider) slider.value = String(idx);
      updatePaleoYearLabel();
    }
  }
  if (bgLayer === 'paleo_biomes' && beyerSyncEra) {
    const idx = paleoNearestForEra();
    const bSlider = document.getElementById('beyer-slider');
    if (idx != null && bSlider) {
      bSlider.value = String(idx);
      if (typeof updateBeyerYearLabel === 'function') updateBeyerYearLabel();
      applyBeyerLayer();
    }
  }
});

// Палео-слайдер (живёт внутри bg-sub-paleo).
const paleoSlider = document.getElementById('paleo-slider');
const paleoSyncCb = document.getElementById('paleo-sync-era');
paleoSlider?.addEventListener('input', () => {
  // Когда пользователь вручную двигает слайдер — отключаем sync.
  if (paleoSyncCb && paleoSyncCb.checked) {
    paleoSyncCb.checked = false;
    paleoSyncEra = false;
  }
  updatePaleoYearLabel();
  applyClimateLayer();
  refreshClimPanel();
});

// HYDE-слайдер (живёт внутри bg-sub-hyde).
const hydeSlider = document.getElementById('hyde-slider');
const hydeSyncCb = document.getElementById('hyde-sync-era');
hydeSlider?.addEventListener('input', () => {
  if (hydeSyncCb && hydeSyncCb.checked) {
    hydeSyncCb.checked = false;
    hydeSyncEra = false;
  }
  hydeYearIdx = +hydeSlider.value;
  applyHydeLayer();
});
hydeSyncCb?.addEventListener('change', () => {
  hydeSyncEra = hydeSyncCb.checked;
  if (hydeSyncEra) {
    hydeYearIdx = nearestHydeIdx();
    if (hydeSlider) hydeSlider.value = String(hydeYearIdx);
    applyHydeLayer();
  }
});

// Заполнить datalist для HYDE-стопов (отметки на слайдере).
(function initHydeDatalist() {
  const dl = document.getElementById('hyde-stops');
  if (!dl) return;
  HYDE_YEARS.forEach((y, i) => {
    const opt = document.createElement('option');
    opt.value = String(i);
    opt.label = y.label;
    dl.appendChild(opt);
  });
})();
const strictDatingCb = document.getElementById('strict-dating');
strictDatingCb?.addEventListener('change', () => {
  strictDating = strictDatingCb.checked;
  applyFilters();
});

const overlapOpacityCb = document.getElementById('overlap-opacity');
overlapOpacityCb?.addEventListener('change', () => {
  overlapOpacity = overlapOpacityCb.checked;
  applyFilters();
});

paleoSyncCb?.addEventListener('change', () => {
  paleoSyncEra = paleoSyncCb.checked;
  if (paleoSyncEra) {
    const idx = paleoNearestForEra();
    if (idx != null && paleoSlider) {
      paleoSlider.value = String(idx);
      updatePaleoYearLabel();
    }
  }
});

// Beyer 2020 палеобиомы — слайдер по тем же 15 стопам что у палеоклимата.
const beyerSlider = document.getElementById('beyer-slider');
const beyerSyncCb = document.getElementById('beyer-sync-era');
function updateBeyerYearLabel() {
  if (!beyerSlider || !timeAxis.length) return;
  const idx = +beyerSlider.value;
  const stop = timeAxis[idx];
  if (!stop) return;
  beyerYearCe = stop.year_ce;
  const label = document.getElementById('beyer-year-label');
  if (label) label.textContent = stop.label + (stop.year_ce === 1990 ? ' (= modern)' : '');
}
beyerSlider?.addEventListener('input', () => {
  if (beyerSyncCb && beyerSyncCb.checked) {
    beyerSyncCb.checked = false;
    beyerSyncEra = false;
  }
  updateBeyerYearLabel();
  applyBeyerLayer();
  refreshClimPanel();
});
beyerSyncCb?.addEventListener('change', () => {
  beyerSyncEra = beyerSyncCb.checked;
  if (beyerSyncEra) {
    const idx = paleoNearestForEra();
    if (idx != null && beyerSlider) {
      beyerSlider.value = String(idx);
      updateBeyerYearLabel();
      applyBeyerLayer();
    }
  }
});

chronologySelect.addEventListener('change', () => {
  currentChronology = chronologySelect.value;
  rebuildEraSelect();
  applyFilters();
});

// Клавиатурные шорткаты:
//   ←/→ — эпохи
//   ↑/↓ — климатическая переменная в чипах (только когда bgLayer='climate')
//   Esc — сброс выбора и попапов (в режиме линейки — выключить линейку)
//   Backspace / Delete — в режиме линейки удалить последнюю точку
//   / — фокус в строку поиска места
document.addEventListener('keydown', (e) => {
  const tag = (e.target && e.target.tagName) || '';
  if (['INPUT', 'SELECT', 'TEXTAREA'].includes(tag)) return;

  if (measure.active && e.key === 'Escape') {
    stopMeasure();
    e.preventDefault();
    return;
  }
  if (measure.active && (e.key === 'Backspace' || e.key === 'Delete')) {
    if (measure.points.length) removeMeasurePoint(measure.points.length - 1);
    e.preventDefault();
    return;
  }
  if (e.key === '/') {
    psInput.focus();
    e.preventDefault();
    return;
  }

  if (e.key === 'Escape') {
    closeGeoInfo();
    document.querySelectorAll('.maplibregl-popup').forEach(el => {
      const closeBtn = el.querySelector('.maplibregl-popup-close-button');
      if (closeBtn) closeBtn.click();
    });
    const cg = document.getElementById('climatograph');
    if (cg) cg.style.display = 'none';
    highlightBiome(null);
    e.preventDefault();
    return;
  }

  if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
    if (!eras.length) return;
    const idx = eras.findIndex(x => x.id === currentEra);
    if (idx < 0) return;
    const next = e.key === 'ArrowLeft' ? Math.max(0, idx - 1) : Math.min(eras.length - 1, idx + 1);
    if (next === idx) return;
    currentEra = eras[next].id;
    eraSelect.value = currentEra;
    updateEraDesc();
    applyFilters();
    if (bgLayer === 'hyde') applyHydeLayer();
    e.preventDefault();
    return;
  }

  if (e.key === 'ArrowUp' || e.key === 'ArrowDown') {
    // ↑↓ ходит по чипам block 1 (нет / climate-vars / biomes / ethnic).
    // Активно только когда уже в режиме block 1 (т.е. не paleo / не hyde).
    if (!['none', 'climate', 'biomes', 'ethnic'].includes(bgLayer)) return;
    const idx = BG_CHIP_ORDER.findIndex(c =>
      c.bg === bgLayer && (c.var === undefined || c.var === currentLayer)
    );
    if (idx < 0) return;
    const next = e.key === 'ArrowUp'
      ? Math.max(0, idx - 1)
      : Math.min(BG_CHIP_ORDER.length - 1, idx + 1);
    if (next === idx) return;
    const target = BG_CHIP_ORDER[next];
    bgLayer = target.bg;
    if (target.var) currentLayer = target.var;
    updateLayerDesc();
    applyBgLayer();
    e.preventDefault();
    return;
  }
});
function updateLayerDesc() {
  const el = document.getElementById('layer-desc');
  if (el) {
    let key = '';
    if (bgLayer === 'climate' || bgLayer === 'paleo') key = currentLayer;
    else if (bgLayer === 'biomes' || bgLayer === 'ethnic') key = bgLayer;
    el.textContent = LAYER_DESCRIPTIONS[key] || '';
  }
  updateColorbar();
}

function updateColorbar() {
  const el = document.getElementById('layer-colorbar');
  if (!el) return;
  if (bgLayer !== 'climate' && bgLayer !== 'paleo') {
    el.style.display = 'none';
    return;
  }
  const p = LAYER_PALETTES[currentLayer];
  if (!p) {
    el.style.display = 'none';
    return;
  }
  const stops = COLORMAPS[p.cmap] || ['#000', '#fff'];
  const cssGradient = `linear-gradient(to right, ${stops.join(', ')})`;
  const mid = (p.vmin + p.vmax) / 2;
  // Форматирование числа: целое для больших, 1 знак для малых
  const fmt = (v) => Math.abs(v) >= 100 ? Math.round(v).toString()
                  : Math.abs(v) >= 10  ? v.toFixed(0)
                  : v.toFixed(1);
  el.style.display = 'block';
  el.innerHTML = `
    <div class="colorbar-bar" style="background:${cssGradient}"></div>
    <div class="colorbar-labels">
      <span>${fmt(p.vmin)}</span>
      <span>${fmt(mid)}</span>
      <span>${fmt(p.vmax)} ${p.unit}</span>
    </div>
  `;
}

// Radio-переключатель «Подложка». Радио-варианты: none, climate, paleo, hyde.
// Климат-radio собирательный — biomes / ethnic выбираются чипами внутри.
document.querySelectorAll('input[name="bg-layer"]').forEach(r => {
  r.addEventListener('change', () => {
    if (!r.checked) return;
    bgLayer = r.value;
    // Если переключаемся на climate из вне (из none/paleo/hyde),
    // и переменная невалидна — сброс на bio_1.
    if (bgLayer === 'climate' && !CLIMATE_VARS.includes(currentLayer)) {
      currentLayer = 'bio_1';
    }
    if (bgLayer === 'paleo' && !PALEO_VARS.has(currentLayer)) {
      currentLayer = 'bio_1';
    }
    // Sync слайдеров при первом включении соответствующего режима.
    if (bgLayer === 'paleo' && paleoSyncEra) {
      const idx = paleoNearestForEra();
      if (idx != null && paleoSlider) {
        paleoSlider.value = String(idx);
        updatePaleoYearLabel();
      }
    }
    if (bgLayer === 'hyde' && hydeSyncEra) {
      hydeYearIdx = nearestHydeIdx();
      if (hydeSlider) hydeSlider.value = String(hydeYearIdx);
    }
    if (bgLayer === 'paleo_biomes' && beyerSyncEra) {
      const idx = paleoNearestForEra();
      const bSlider = document.getElementById('beyer-slider');
      if (idx != null && bSlider) {
        bSlider.value = String(idx);
        if (typeof updateBeyerYearLabel === 'function') updateBeyerYearLabel();
      }
    }
    updateLayerDesc();
    applyBgLayer();
  });
});

// Снять выбор с любых radio (палео/hyde в block 2) — используется при клике
// чипов в block 1, чтобы radio не оставались визуально checked.
function uncheckTimeRadios() {
  document.querySelectorAll('input[name="bg-layer"]').forEach(r => { r.checked = false; });
}

// Чип-кнопки для климатических переменных.
document.querySelectorAll('.climate-chip').forEach(btn => {
  btn.addEventListener('click', () => {
    uncheckTimeRadios();
    bgLayer = 'climate';
    currentLayer = btn.dataset.var;
    updateLayerDesc();
    applyBgLayer();
  });
});

// Категориальные чипы: «нет» / «биомы» / «этногруппы».
document.querySelectorAll('.category-chip').forEach(btn => {
  btn.addEventListener('click', () => {
    uncheckTimeRadios();
    bgLayer = btn.dataset.bg;
    updateLayerDesc();
    applyBgLayer();
  });
});
document.querySelectorAll('.paleo-chip').forEach(btn => {
  btn.addEventListener('click', () => {
    bgLayer = 'paleo';
    document.querySelector('input[name="bg-layer"][value="paleo"]').checked = true;
    currentLayer = btn.dataset.var;
    if (paleoSyncEra) {
      const idx = paleoNearestForEra();
      if (idx != null && paleoSlider) {
        paleoSlider.value = String(idx);
        updatePaleoYearLabel();
      }
    }
    updateLayerDesc();
    applyBgLayer();
  });
});
document.querySelectorAll('.hyde-chip').forEach(btn => {
  btn.addEventListener('click', () => {
    const wasHyde = bgLayer === 'hyde';
    bgLayer = 'hyde';
    document.querySelector('input[name="bg-layer"][value="hyde"]').checked = true;
    hydeVar = btn.dataset.var;
    if (!wasHyde && hydeSyncEra) {
      hydeYearIdx = nearestHydeIdx();
      if (hydeSlider) hydeSlider.value = String(hydeYearIdx);
    }
    applyBgLayer();
  });
});

showAiPolygons.addEventListener('change', () => {
  aiPolygonsVisible = showAiPolygons.checked;
  applyFilters();
});
showNomadic.addEventListener('change', () => {
  nomadicVisible = showNomadic.checked;
  applyFilters();
});
showMaritime.addEventListener('change', () => {
  maritimeVisible = showMaritime.checked;
  applyFilters();
});
showGeography.addEventListener('change', () => {
  geographyVisible = showGeography.checked;
  applyFilters();
});

showBorders.addEventListener('change', () => {
  bordersVisible = showBorders.checked;
  for (const lid of ['geography-borders-halo', 'geography-borders', 'geography-country-labels']) {
    if (map.getLayer(lid)) {
      map.setLayoutProperty(lid, 'visibility', bordersVisible ? 'visible' : 'none');
    }
  }
});

showOsmHistoric.addEventListener('change', () => {
  osmHistoricVisible = showOsmHistoric.checked;
  if (map.getLayer('osm-historic')) {
    map.setLayoutProperty('osm-historic', 'visibility', osmHistoricVisible ? 'visible' : 'none');
  }
});

showRoads?.addEventListener('change', () => {
  if (map.getLayer('geography-roads')) {
    map.setLayoutProperty('geography-roads', 'visibility',
      showRoads.checked ? 'visible' : 'none');
  }
});

showSatellite?.addEventListener('change', () => {
  if (map.getLayer('satellite')) {
    map.setLayoutProperty('satellite', 'visibility',
      showSatellite.checked ? 'visible' : 'none');
  }
});

// ─── Клик по карте: один попап на клик ───
// Слои с попапами регистрируются через registerClickLayer. Клик собирает объекты
// всех таких слоёв в радиусе CLICK_RADIUS_PX (в мелкие точки легче попасть) и берёт
// самый «точный» класс геометрии: точки → линии → полигоны. Один объект — сразу
// его попап, несколько — список на выбор; объекты остальных классов (AI-ареал под
// поселением и т. п.) — ссылками «Также здесь». Если не задет ни один слой
// с попапом — карточка гео-объекта (когда включена «кликабельность»).
const CLICK_RADIUS_PX = 6;
const CLICK_LIST_MAX = 12;
const clickLayers = [];  // { group, layers, kind, title(p), html(p), swatch?(p), enabled?() }
let clickPopup = null;

function registerClickLayer(spec) {
  if (!clickLayers.some(s => s.group === spec.group)) clickLayers.push(spec);
}

function _geomRank(f) {
  const t = f.geometry?.type || '';
  if (t.endsWith('Point')) return 0;
  if (t.endsWith('LineString')) return 1;
  return 2;
}

function featuresAtClick(point) {
  const box = [[point.x - CLICK_RADIUS_PX, point.y - CLICK_RADIUS_PX],
               [point.x + CLICK_RADIUS_PX, point.y + CLICK_RADIUS_PX]];
  const items = [];
  const seen = new Set();
  for (const spec of clickLayers) {
    if (spec.enabled && !spec.enabled()) continue;
    const layers = spec.layers.filter(l => map.getLayer(l));
    if (!layers.length) continue;
    for (const f of map.queryRenderedFeatures(box, { layers })) {
      // Один объект приходит из нескольких тайлов и слоёв (заливка + контур) — склеиваем.
      const key = spec.group + '|' + (f.id ?? JSON.stringify(f.properties));
      if (seen.has(key)) continue;
      seen.add(key);
      const dist = f.geometry.type === 'Point' ? map.project(f.geometry.coordinates).dist(point) : 0;
      items.push({ spec, p: f.properties || {}, rank: _geomRank(f), dist });
    }
  }
  return items.sort((a, b) => a.rank - b.rank || a.dist - b.dist);
}

function _clickLabel(it) {
  const sw = it.spec.swatch ? `<span class="culture-tag" style="background:${it.spec.swatch(it.p)}"></span>` : '';
  return `${sw}${escHtml(it.spec.title(it.p) || '(без названия)')}`;
}

function showClickPopup(lngLat, items) {
  const top = items.filter(it => it.rank === items[0].rank);
  const lower = items.filter(it => it.rank !== items[0].rank);
  const pick = it => `data-pick="${items.indexOf(it)}"`;
  const also = lower.length
    ? `<div class="click-also">Также здесь: ${lower.slice(0, 6).map(it =>
        `<span class="click-link" ${pick(it)}>${_clickLabel(it)}</span> <span class="click-kind">${it.spec.kind}</span>`
      ).join(' · ')}</div>`
    : '';
  const more = top.length > CLICK_LIST_MAX
    ? `<div class="click-kind">…и ещё ${top.length - CLICK_LIST_MAX} — приблизьте карту</div>` : '';
  const initial = top.length === 1
    ? top[0].spec.html(top[0].p) + also
    : `<div class="popup-content"><h3>Здесь ${top.length} ${top.length < 5 ? 'объекта' : 'объектов'}</h3>
        ${top.slice(0, CLICK_LIST_MAX).map(it =>
          `<div class="click-row" ${pick(it)}>${_clickLabel(it)} <span class="click-kind">${it.spec.kind}</span></div>`
        ).join('')}${more}</div>${also}`;
  const el = document.createElement('div');
  el.innerHTML = initial;
  el.addEventListener('click', (ev) => {
    const row = ev.target.closest('[data-pick]');
    if (row) {
      const it = items[+row.dataset.pick];
      el.innerHTML = it.spec.html(it.p) +
        '<div class="click-also"><span class="click-link" data-back>← назад</span></div>';
    } else if (ev.target.closest('[data-back]')) {
      el.innerHTML = initial;
    }
  });
  if (clickPopup) clickPopup.remove();
  clickPopup = new maplibregl.Popup().setLngLat(lngLat).setDOMContent(el).addTo(map);
}

map.on('click', (e) => {
  const items = featuresAtClick(e.point);
  if (items.length) showClickPopup(e.lngLat, items);
  else if (geographyClickable) geographyClick(e);
});

// Описания 14 классов биомов Olson 2001 (через RESOLVE Ecoregions 2017).
const BIOME_LABELS = {
  1:  'Тропические/субтропические влажные широколистные леса',
  2:  'Тропические/субтропические сухие широколистные леса',
  3:  'Тропические/субтропические хвойные леса',
  4:  'Умеренные широколиственные и смешанные леса',
  5:  'Умеренные хвойные леса',
  6:  'Бореальные леса / тайга',
  7:  'Тропические/субтропические луга, саванны и кустарники',
  8:  'Умеренные луга, саванны и кустарники (степь)',
  9:  'Затопляемые луга и саванны',
  10: 'Горные луга и кустарники',
  11: 'Тундра',
  12: 'Средиземноморские леса, редколесья и кустарники',
  13: 'Пустыни и ксерофитные кустарники',
  14: 'Мангры',
  98: 'Озёра (тип внутренних вод)',
  99: 'Скалы и лёд',
};

showMinerals.addEventListener('change', () => {
  mineralsVisible = showMinerals.checked;
  if (map.getLayer('minerals')) {
    map.setLayoutProperty('minerals', 'visibility', mineralsVisible ? 'visible' : 'none');
  }
  const legend = document.getElementById('minerals-legend');
  if (legend) legend.style.display = mineralsVisible ? 'block' : 'none';
});

showMurdock.addEventListener('change', () => {
  murdockVisible = showMurdock.checked;
  if (murdockVisible && showMurdockSubs.checked) {
    showMurdockSubs.checked = false;
    murdockSubsVisible = false;
    if (map.getLayer('murdock-subsistence')) map.setLayoutProperty('murdock-subsistence', 'visibility', 'none');
    const sl = document.getElementById('murdock-subs-legend'); if (sl) sl.style.display = 'none';
  }
  if (map.getLayer('murdock')) {
    map.setLayoutProperty('murdock', 'visibility', murdockVisible ? 'visible' : 'none');
  }
  const legend = document.getElementById('murdock-legend');
  if (legend) legend.style.display = murdockVisible ? 'block' : 'none';
});

showMurdockSubs.addEventListener('change', () => {
  murdockSubsVisible = showMurdockSubs.checked;
  if (murdockSubsVisible && showMurdock.checked) {
    showMurdock.checked = false;
    murdockVisible = false;
    if (map.getLayer('murdock')) map.setLayoutProperty('murdock', 'visibility', 'none');
    const ml = document.getElementById('murdock-legend'); if (ml) ml.style.display = 'none';
  }
  if (map.getLayer('murdock-subsistence')) {
    map.setLayoutProperty('murdock-subsistence', 'visibility', murdockSubsVisible ? 'visible' : 'none');
  }
  const legend = document.getElementById('murdock-subs-legend');
  if (legend) legend.style.display = murdockSubsVisible ? 'block' : 'none';
});

showGlottolog.addEventListener('change', () => {
  glottologVisible = showGlottolog.checked;
  if (map.getLayer('glottolog-languages')) {
    map.setLayoutProperty('glottolog-languages', 'visibility', glottologVisible ? 'visible' : 'none');
  }
  const legend = document.getElementById('glottolog-legend');
  if (legend) legend.style.display = glottologVisible ? 'block' : 'none';
});

function glottologPopupHtml(p) {
  const html = `
    <div class="popup-content">
      <h3>${p.language_name || p.languoid_id} <span class="ds-badge ds-real" title="Glottolog">📖</span></h3>
      <div class="meta">Семья: ${p.family_name || p.family_id || '(изолят)'}</div>
      <div class="meta">Macroarea: ${p.macroarea || '—'}</div>
      ${p.iso ? `<div class="meta">ISO 639-3: ${p.iso}</div>` : ''}
      ${p.is_isolate === 'true' || p.is_isolate === true ? '<div class="meta"><em>языковой изолят</em></div>' : ''}
      <div class="source"><a href="https://glottolog.org/resource/languoid/id/${p.languoid_id}" target="_blank">Открыть в Glottolog →</a></div>
      <div class="source">Hammarström, Forkel, Haspelmath et al. CC-BY 4.0.</div>
    </div>`;
  return html;
}
registerClickLayer({
  group: 'glottolog', layers: ['glottolog-languages'], kind: 'язык',
  enabled: () => glottologVisible,
  title: p => p.language_name || p.languoid_id,
  html: glottologPopupHtml,
});
map.on('mouseenter', 'glottolog-languages', () => {
  if (glottologVisible) map.getCanvas().style.cursor = 'pointer';
});
map.on('mouseleave', 'glottolog-languages', () => map.getCanvas().style.cursor = '');

function murdockPopupHtml(p) {
  const html = `
    <div class="popup-content">
      <h3>${p.name || '(без названия)'} <span class="ds-badge ds-real" title="Murdock 1967 / D-PLACE CC0">📖</span></h3>
      <div class="meta"><strong>${p.region_label || ''}</strong></div>
      ${p.subregion_code ? `<div class="meta">Код: ${p.society_id} (подгруппа ${p.subregion_code})</div>` : ''}
      ${p.alt_names ? `<div class="meta">Другие имена: ${p.alt_names}</div>` : ''}
      ${p.focal_year ? `<div class="meta">Дата описания: ~${p.focal_year} CE</div>` : ''}
      ${p.glottocode ? `<div class="meta">Glottocode: <a href="https://glottolog.org/resource/languoid/id/${p.glottocode}" target="_blank">${p.glottocode}</a></div>` : ''}
      ${p.hraf_link ? `<div class="source"><a href="${p.hraf_link}" target="_blank">HRAF eHRAF →</a></div>` : ''}
      <div class="source">Murdock 1967, Ethnographic Atlas (via D-PLACE, CC0).</div>
    </div>`;
  return html;
}
registerClickLayer({
  group: 'murdock', layers: ['murdock'], kind: 'народ (Murdock)',
  enabled: () => murdockVisible,
  title: p => p.name,
  html: murdockPopupHtml,
});
map.on('mouseenter', 'murdock', () => {
  if (murdockVisible) map.getCanvas().style.cursor = 'pointer';
});
map.on('mouseleave', 'murdock', () => map.getCanvas().style.cursor = '');

function murdockSubsPopupHtml(p) {
  // Сводка укладов: ранжируем по коду 0..9 убывающе.
  const subsKeys = ['agriculture', 'animal_husbandry', 'fishing', 'hunting', 'gathering'];
  const rows = subsKeys
    .map(k => ({k, v: Number.isFinite(+p['subs_' + k]) ? +p['subs_' + k] : null}))
    .filter(r => r.v !== null)
    .sort((a, b) => b.v - a.v);
  const subsHtml = rows.length
    ? `<table style="width:100%;font-size:11px;margin-top:4px;border-collapse:collapse;">${
        rows.map(r => `<tr><td style="padding:1px 4px;">${SUBS_RU[r.k] || r.k}</td><td style="padding:1px 4px;text-align:right;color:#aaa;">${SUBS_BIN_LABEL[r.v] || r.v}</td></tr>`).join('')
      }</table>` : '';
  const dom = p.subs_dom ? `<div class="meta">Доминирует: <strong style="color:#f6c14b;">${SUBS_RU[p.subs_dom] || p.subs_dom}</strong></div>` : '';
  const html = `
    <div class="popup-content">
      <h3>${p.name || '(без названия)'} <span class="ds-badge ds-real" title="Murdock 1967 / D-PLACE CC0">📖</span></h3>
      <div class="meta"><strong>${p.region_label || ''}</strong></div>
      ${p.focal_year ? `<div class="meta">Дата описания: ~${p.focal_year} CE</div>` : ''}
      ${dom}
      ${subsHtml}
      ${p.glottocode ? `<div class="meta" style="margin-top:4px;">Glottocode: <a href="https://glottolog.org/resource/languoid/id/${p.glottocode}" target="_blank">${p.glottocode}</a></div>` : ''}
      ${p.hraf_link ? `<div class="source"><a href="${p.hraf_link}" target="_blank">HRAF eHRAF →</a></div>` : ''}
      <div class="source">Murdock 1967, EA001–005 (via D-PLACE, CC0).</div>
    </div>`;
  return html;
}
registerClickLayer({
  group: 'murdock-subsistence', layers: ['murdock-subsistence'], kind: 'хоз. уклад',
  enabled: () => murdockSubsVisible,
  title: p => p.name,
  html: murdockSubsPopupHtml,
});
map.on('mouseenter', 'murdock-subsistence', () => {
  if (murdockSubsVisible) map.getCanvas().style.cursor = 'pointer';
});
map.on('mouseleave', 'murdock-subsistence', () => map.getCanvas().style.cursor = '');

function ethnicGroupPopupHtml(p) {
  const html = `
    <div class="popup-content">
      <h3>${p.group || '(без названия)'} <span class="ds-badge ds-real" title="Cederman et al., GeoEPR-2021">📖</span></h3>
      <div class="meta"><strong>${p.country || ''}</strong></div>
      ${p.status ? `<div class="meta">Статус EPR: <strong>${p.status}</strong></div>` : ''}
      ${(p.from && p.to) ? `<div class="meta">Период: ${p.from} – ${p.to}</div>` : ''}
      ${p.type ? `<div class="meta">Тип ареала: ${p.type}</div>` : ''}
      <div class="source">Cederman et al., GeoEPR-2021 (ETH Zürich), CC-BY-NC.</div>
    </div>`;
  return html;
}
registerClickLayer({
  group: 'ethnic-groups', layers: ['ethnic-groups-fill'], kind: 'этногруппа (GeoEPR)',
  enabled: () => bgLayer === 'ethnic',
  title: p => p.group,
  html: ethnicGroupPopupHtml,
});
map.on('mouseenter', 'ethnic-groups-fill', () => {
  if (bgLayer === 'ethnic') map.getCanvas().style.cursor = 'help';
});
map.on('mouseleave', 'ethnic-groups-fill', () => map.getCanvas().style.cursor = '');

const MINERAL_LABELS = {
  ferrous:    'чёрные металлы',
  nonferrous: 'цветные металлы',
  precious:   'драгоценные / радиоактивные',
  nonmetal:   'неметаллы',
};

function mineralPopupHtml(p) {
  const html = `
    <div class="popup-content">
      <h3>${p.name || '(без названия)'} <span class="ds-badge ds-real" title="USGS MRDS">📖</span></h3>
      <div class="meta"><strong>${MINERAL_LABELS[p.category] || p.category}</strong></div>
      ${p.commodities ? `<div class="meta">${p.commodities}</div>` : ''}
      ${p.dev_stat ? `<div class="meta">${p.dev_stat}</div>` : ''}
      ${(p.country || p.state) ? `<div class="meta">${[p.state, p.country].filter(Boolean).join(', ')}</div>` : ''}
      <div class="source">USGS Mineral Resources Data System (public domain).</div>
    </div>`;
  return html;
}
registerClickLayer({
  group: 'minerals', layers: ['minerals'], kind: 'месторождение',
  enabled: () => mineralsVisible,
  title: p => p.name,
  html: mineralPopupHtml,
});
map.on('mouseenter', 'minerals', () => {
  if (mineralsVisible) map.getCanvas().style.cursor = 'pointer';
});
map.on('mouseleave', 'minerals', () => map.getCanvas().style.cursor = '');

// Биомы: попап убран. Информация показывается в климатографе по двойному клику
// (включая регион, биом + ECO_NAME, рельеф, почву, био-индексы).

function osmHistoricPopupHtml(p) {
  const name = p.name_ru || p.name || '(без названия)';
  const typeLabel = p.historic === 'fort' ? 'Крепость / городище' : 'Археологический памятник';
  const wikiUrl = (p.wikidata)
    ? `https://www.wikidata.org/wiki/${p.wikidata}`
    : (p.wikipedia ? `https://en.wikipedia.org/wiki/${encodeURIComponent(p.wikipedia.replace(/^[a-z]+:/, ''))}`
       : (p.name ? `https://ru.wikipedia.org/wiki/${encodeURIComponent(p.name)}` : null));
  const dates = (p.start_date || p.end_date)
    ? `<div class="meta">${p.start_date || '?'} — ${p.end_date || '?'}</div>` : '';
  const html = `
    <div class="popup-content">
      <h3>${name}</h3>
      <div class="meta">${typeLabel} <span class="muted">(OSM ${p.osm_id || ''})</span></div>
      ${dates}
      ${p.description ? `<div>${p.description}</div>` : ''}
      ${wikiUrl ? `<div class="source"><a href="${wikiUrl}" target="_blank" rel="noopener">Открыть в Wikipedia →</a></div>` : ''}
    </div>`;
  return html;
}
registerClickLayer({
  group: 'osm-historic', layers: ['osm-historic'], kind: 'памятник (OSM)',
  title: p => p.name_ru || p.name,
  html: osmHistoricPopupHtml,
});
map.on('mouseenter', 'osm-historic', () => map.getCanvas().style.cursor = 'pointer');
map.on('mouseleave', 'osm-historic', () => map.getCanvas().style.cursor = '');

function clearGeoHighlight() {
  for (const lid of ['geography-highlight-fill', 'geography-highlight-line', 'geography-highlight-circle']) {
    if (map.getLayer(lid)) map.setFilter(lid, ['==', ['get', 'name'], '__none__']);
  }
  setRiverEndpoints(null, null);
}

// Подсветка истока/устья реки — два кружка с подписями.
function setRiverEndpoints(source, mouth) {
  const srcId = 'river-endpoints-source';
  const features = [];
  if (source) features.push({
    type: 'Feature', properties: { kind: 'source', label: '🌱 исток' },
    geometry: { type: 'Point', coordinates: source },
  });
  if (mouth) features.push({
    type: 'Feature', properties: { kind: 'mouth', label: '🌊 устье' },
    geometry: { type: 'Point', coordinates: mouth },
  });
  const data = { type: 'FeatureCollection', features };
  const existing = map.getSource(srcId);
  if (existing) {
    existing.setData(data);
  } else {
    map.addSource(srcId, { type: 'geojson', data });
    map.addLayer({
      id: 'river-endpoints-halo', type: 'circle', source: srcId,
      paint: {
        'circle-radius': 11,
        'circle-color': '#fff',
        'circle-opacity': 0.85,
        'circle-stroke-color': '#1a1a1a',
        'circle-stroke-width': 1,
      },
    });
    map.addLayer({
      id: 'river-endpoints-circle', type: 'circle', source: srcId,
      paint: {
        'circle-radius': 7,
        'circle-color': ['match', ['get', 'kind'],
          'source', '#3aa260',  // зелёный исток
          'mouth',  '#3a7e9c',  // синий устье
          '#888'],
        'circle-stroke-color': '#fff',
        'circle-stroke-width': 2,
      },
    });
    map.addLayer({
      id: 'river-endpoints-label', type: 'symbol', source: srcId,
      layout: {
        'text-field': ['get', 'label'],
        'text-size': 12,
        'text-anchor': 'top',
        'text-offset': [0, 0.9],
        'text-allow-overlap': true,
      },
      paint: {
        'text-color': '#1a1a1a',
        'text-halo-color': '#fff',
        'text-halo-width': 2,
      },
    });
  }
}

function setGeoHighlight(name, geoType, nameRu) {
  if (!name && !nameRu) {
    clearGeoHighlight();
    return;
  }
  // Если задан name_ru — матчим по нему (объединяет Donau+Danube → Дунай и т. п.).
  // Иначе fallback на name.
  const baseFilter = nameRu
    ? ['any', ['==', ['get', 'name_ru'], nameRu], ['==', ['get', 'name'], name]]
    : ['==', ['get', 'name'], name];
  // Fill: только для полигональных типов
  if (map.getLayer('geography-highlight-fill')) {
    map.setFilter('geography-highlight-fill', ['all',
      baseFilter,
      ['in', ['get', 'geo_type'],
        ['literal', ['lake', 'marine', 'mountain', 'desert', 'plateau', 'lowland', 'tundra', 'peninsula', 'island', 'geoarea']]]
    ]);
  }
  // Line: реки + обводка тех же полигонов
  if (map.getLayer('geography-highlight-line')) {
    map.setFilter('geography-highlight-line', ['all',
      baseFilter,
      ['in', ['get', 'geo_type'],
        ['literal', ['river', 'lake', 'marine', 'mountain', 'desert', 'plateau', 'lowland', 'tundra', 'peninsula', 'island', 'geoarea', 'coast']]]
    ]);
  }
  // Circle: для городов
  if (map.getLayer('geography-highlight-circle')) {
    map.setFilter('geography-highlight-circle', ['all',
      baseFilter,
      ['==', ['get', 'geo_type'], 'city']
    ]);
  }
}

function featureBboxArea(f) {
  const g = f.geometry;
  if (!g) return Infinity;
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  const visit = (coords, depth) => {
    if (depth === 0) {
      const [x, y] = coords;
      if (x < minX) minX = x; if (x > maxX) maxX = x;
      if (y < minY) minY = y; if (y > maxY) maxY = y;
    } else {
      for (const sub of coords) visit(sub, depth - 1);
    }
  };
  const t = g.type;
  if (t === 'Polygon') visit(g.coordinates, 2);
  else if (t === 'MultiPolygon') visit(g.coordinates, 3);
  else if (t === 'LineString') visit(g.coordinates, 1);
  else if (t === 'MultiLineString') visit(g.coordinates, 2);
  else if (t === 'Point') return 0; // точка — самый "specific"
  else return Infinity;
  return (maxX - minX) * (maxY - minY);
}

function closeGeoInfo() {
  const el = document.getElementById('geo-info');
  if (el) { el.style.display = 'none'; el.innerHTML = ''; }
  clearGeoHighlight();
}

function geographyPopup(e, picked) {
  const f = picked || (e.features && e.features[0]);
  if (!f) return;
  const p = f.properties || {};
  const name = p.name_ru || p.name || '';
  const displayName = name || '(без названия)';
  const typeLabel = GEO_TYPE_LABELS[p.geo_type] || p.geo_type || '';
  const featCla = p.featurecla ? ` <span class="muted">(${p.featurecla})</span>` : '';
  let extra = '';
  if (p.geo_type === 'city' && p.pop_max) {
    extra += `<div class="meta">Население: ~${Number(p.pop_max).toLocaleString('ru-RU')}</div>`;
  }
  if (p.adm0name) {
    extra += `<div class="meta">${p.adm0name}</div>`;
  }
  // Для рек — подсветим исток и устье через серверный endpoint /river_geometry
  // (полная, не обрезанная по тайлу геометрия).
  if (p.geo_type === 'river' && p.name) {
    const qs = new URLSearchParams({ name: p.name });
    if (p.name_ru) qs.set('name_ru', p.name_ru);
    fetch('/river_geometry?' + qs.toString())
      .then(r => r.ok ? r.json() : null)
      .then(d => {
        if (d && d.source && d.mouth) setRiverEndpoints(d.source, d.mouth);
        else setRiverEndpoints(null, null);
      })
      .catch(() => setRiverEndpoints(null, null));
  } else {
    setRiverEndpoints(null, null);
  }
  const wikiUrl = name
    ? `https://ru.wikipedia.org/wiki/${encodeURIComponent(name)}`
    : null;
  setGeoHighlight(p.name, p.geo_type, p.name_ru);
  const el = document.getElementById('geo-info');
  if (!el) return;
  el.innerHTML = `
    <span class="gi-close" onclick="closeGeoInfo()" title="Закрыть (Esc)">×</span>
    <h3>${displayName}</h3>
    <div class="meta">${typeLabel}${featCla}</div>
    ${extra}
    ${wikiUrl ? `<div class="source"><a href="${wikiUrl}" target="_blank" rel="noopener">Открыть в Wikipedia →</a></div>` : ''}
  `;
  el.style.display = '';
}

// Клик по гео-объекту (когда включена «кликабельность»): ищет все features под
// курсором среди гео-слоёв, выбирает самый "specific" (с наименьшим bbox) — чтобы
// вложенные полигоны (Малый Кавказ внутри Кавказа) перекрывали родительский.
// Вызывается общим диспетчером кликов, только если не задет ни один слой с попапом.
function geographyClick(e) {
  const layers = GEOGRAPHY_CLICK_LAYERS.filter(l => map.getLayer(l));
  const hits = map.queryRenderedFeatures(e.point, { layers });
  if (!hits.length) return;
  // Самый малый по bbox — наиболее specific
  let best = hits[0];
  let bestArea = featureBboxArea(best);
  for (let i = 1; i < hits.length; i++) {
    const a = featureBboxArea(hits[i]);
    if (a < bestArea) {
      best = hits[i];
      bestArea = a;
    }
  }
  geographyPopup(e, best);
}

// Курсор pointer при наведении на гео-объект (когда clickable включён)
for (const lid of GEOGRAPHY_CLICK_LAYERS) {
  map.on('mouseenter', lid, () => {
    if (geographyClickable) map.getCanvas().style.cursor = 'pointer';
  });
  map.on('mouseleave', lid, () => {
    if (geographyClickable) map.getCanvas().style.cursor = '';
  });
}

geoClickable.addEventListener('change', () => {
  geographyClickable = geoClickable.checked;
});

// 9. Попапы поселений и AI-полигонов
// Иконки и подписи источников данных
const DATA_SOURCE_BADGES = {
  academic:              { icon: '📖', label: 'Академический источник' },
  wikidata:              { icon: 'WD', label: 'Wikidata' },
  osm:                   { icon: 'OSM', label: 'OpenStreetMap' },
  natural_earth:         { icon: 'NE', label: 'Natural Earth' },
  ai_synthesized:        { icon: 'AI', label: 'Описание / атрибут составлен Claude' },
  ai_sketch:             { icon: '⚠ AI', label: 'AI-эскиз — нарисовано Claude по памяти' },
  ai_sketch_from_sources:{ icon: '⚠ AI', label: 'AI-эскиз на основе общих сведений из источников' },
};

function dataSourceBadge(src) {
  if (!src) return '';
  const b = DATA_SOURCE_BADGES[src];
  if (!b) return '';
  const cls = src.startsWith('ai') ? 'ds-badge ds-ai' : 'ds-badge ds-real';
  return `<span class="${cls}" title="${b.label}">${b.icon}</span>`;
}

function settlementPopupHtml(p) {
  const c = colorOf(p.culture_id);
  const qid = (p.wikidata_qid || '').replace(/[\[\]']/g, '').trim(); // чистим лишние [' '] из старого формата
  const wikiUrl = qid ? `https://www.wikidata.org/wiki/${qid}` : null;
  const html = `
    <div class="popup-content">
      <h3>${p.name_ru || p.name || '(без названия)'} ${dataSourceBadge(p.data_source)}</h3>
      <div class="meta">
        <span class="culture-tag" style="background:rgb(${c.rgb})"></span>
        ${c.label}
      </div>
      <div class="meta">${formatYear(+p.date_start)} — ${formatYear(+p.date_end)}</div>
      ${p.pop_estimate ? `<div class="meta">Население: ~${p.pop_estimate} (${p.pop_estimate_quality || 'estimate'})</div>` : ''}
      ${p.description_ru ? `<div>${p.description_ru}${p.description_source === 'ai_synthesized' ? ' <span class="ds-note">(описание Claude)</span>' : ''}</div>` : ''}
      ${wikiUrl ? `<div class="source"><a href="${wikiUrl}" target="_blank">${qid}</a></div>` : ''}
      ${p.source_short ? `<div class="source">${p.source_short}</div>` : ''}
    </div>`;
  return html;
}
registerClickLayer({
  group: 'settlements', layers: ['settlements'], kind: 'поселение',
  title: p => p.name_ru || p.name,
  swatch: p => `rgb(${colorOf(p.culture_id).rgb})`,
  html: settlementPopupHtml,
});

function aiPolygonPopupHtml(p) {
  const html = `
    <div class="popup-content">
      <h3>${p.name_ru || p.culture_id}</h3>
      <div class="ai-warning">⚠ ${p.ai_warning || 'ИИ-сгенерированный приближённый набросок, не научный источник.'}</div>
      ${p.description_ru ? `<div>${p.description_ru}</div>` : ''}
      ${p.source_short ? `<div class="source">Тематические работы: ${p.source_short}</div>` : ''}
    </div>`;
  return html;
}
registerClickLayer({
  group: 'ai-polygons', layers: ['ai-polygon-fill'], kind: 'AI-ареал',
  title: p => p.name_ru || p.culture_id,
  swatch: p => `rgb(${colorOf(p.culture_id).rgb})`,
  html: aiPolygonPopupHtml,
});

function nomadicPopupHtml(p) {
  const c = colorOf(p.culture_id);
  const layerLabel = {
    summer_pasture: '🌻 летние пастбища',
    winter_pasture: '❄ зимние пастбища',
    seasonal_route: '↔ сезонные кочёвки',
    directional_route: '⮕ направленная миграция',
  }[p.nomadic_layer] || p.nomadic_layer;
  const html = `
    <div class="popup-content">
      <h3>${p.name_ru || p.culture_id}</h3>
      <div class="meta">
        <span class="culture-tag" style="background:rgb(${c.rgb})"></span>
        ${c.label} · ${layerLabel}
      </div>
      <div class="meta">${formatYear(+p.date_start)} — ${formatYear(+p.date_end)}</div>
      <div class="ai-warning">⚠ ${p.ai_warning || 'ИИ-эскиз по памяти, не научный источник.'}</div>
      ${p.description_ru ? `<div>${p.description_ru}</div>` : ''}
      ${p.source_short ? `<div class="source">Тематические работы: ${p.source_short}</div>` : ''}
    </div>`;
  return html;
}
registerClickLayer({
  group: 'nomadic',
  layers: ['nomadic-summer', 'nomadic-winter', 'nomadic-seasonal-route', 'nomadic-directional-route'],
  kind: 'кочевья',
  title: p => p.name_ru || p.culture_id,
  swatch: p => `rgb(${colorOf(p.culture_id).rgb})`,
  html: nomadicPopupHtml,
});
for (const lid of ['nomadic-summer', 'nomadic-winter',
                   'nomadic-seasonal-route', 'nomadic-directional-route']) {
  map.on('mouseenter', lid, () => map.getCanvas().style.cursor = 'help');
  map.on('mouseleave', lid, () => map.getCanvas().style.cursor = '');
}

function maritimePopupHtml(p) {
  const layerLabel = MARITIME_LABELS[p.maritime_layer] || p.maritime_layer || '';
  const html = `
    <div class="popup-content">
      <h3>${p.name_ru || p.route_id || '(без названия)'} ${dataSourceBadge(p.data_source)}</h3>
      <div class="meta">${layerLabel}</div>
      ${(p.date_start != null && p.date_end != null)
        ? `<div class="meta">${formatYear(+p.date_start)} — ${formatYear(+p.date_end)}</div>` : ''}
      ${p.ai_warning ? `<div class="ai-warning">⚠ ${p.ai_warning}</div>` : ''}
      ${p.description_ru ? `<div>${p.description_ru}</div>` : ''}
      ${p.source_short ? `<div class="source">Тематические работы: ${p.source_short}</div>` : ''}
    </div>`;
  return html;
}
registerClickLayer({
  group: 'maritime', layers: ['maritime-route'], kind: 'морской путь',
  title: p => p.name_ru || p.route_id,
  html: maritimePopupHtml,
});
map.on('mouseenter', 'maritime-route', () => map.getCanvas().style.cursor = 'pointer');
map.on('mouseleave', 'maritime-route', () => map.getCanvas().style.cursor = '');

map.on('mouseenter', 'settlements', () => map.getCanvas().style.cursor = 'pointer');
map.on('mouseleave', 'settlements', () => map.getCanvas().style.cursor = '');

// Hover-tooltip для поселений: компактная подсказка без клика.
const hoverTooltip = document.getElementById('hover-tooltip');
map.on('mousemove', 'settlements', (e) => {
  const f = e.features && e.features[0];
  if (!f || !hoverTooltip) return;
  const p = f.properties || {};
  const c = colorOf(p.culture_id);
  const dates = (p.date_start && p.date_end)
    ? `${formatYear(+p.date_start)} — ${formatYear(+p.date_end)}` : '';
  hoverTooltip.innerHTML = `
    <div style="font-weight:600;color:#f6f6f6;">${p.name_ru || p.name || '(без названия)'}</div>
    <div style="color:#aaa;font-size:11px;">
      <span style="display:inline-block;width:8px;height:8px;border-radius:1px;background:rgb(${c.rgb});margin-right:4px;"></span>${c.label}
    </div>
    ${dates ? `<div style="color:#aaa;font-size:11px;">${dates}</div>` : ''}
  `;
  hoverTooltip.style.display = 'block';
  const rect = map.getCanvas().getBoundingClientRect();
  hoverTooltip.style.left = (e.point.x + 14) + 'px';
  hoverTooltip.style.top  = (e.point.y + 14) + 'px';
});
map.on('mouseleave', 'settlements', () => {
  if (hoverTooltip) hoverTooltip.style.display = 'none';
});
map.on('mouseenter', 'ai-polygon-fill', () => map.getCanvas().style.cursor = 'help');
map.on('mouseleave', 'ai-polygon-fill', () => map.getCanvas().style.cursor = '');

// 10. Climatograph (двойной клик)
let climatographChart = null;
// Последняя точка клика — чтобы перерисовать правую панель при смене слайдера.
let lastClimPoint = null;

async function refreshClimPanel() {
  if (!lastClimPoint) return;
  const cg = document.getElementById('climatograph');
  if (!cg || cg.style.display === 'none') return;
  const { lat, lng } = lastClimPoint;
  try {
    const histActive = ['paleo', 'paleo_biomes', 'hyde'].includes(bgLayer);
    const climReq = fetch(`/climatograph?lat=${lat}&lon=${lng}&era=${currentEra}`);
    const paleoReq = (histActive && paleoYearCe !== 1990)
      ? fetch(`/paleo_bio?lat=${lat}&lon=${lng}&year_ce=${paleoYearCe}`).then(r => r.ok ? r.json() : null).catch(() => null)
      : Promise.resolve(null);
    const paleoClimReq = (histActive && paleoYearCe !== 1990)
      ? fetch(`/climatograph?lat=${lat}&lon=${lng}&era=${currentEra}&year_ce=${paleoYearCe}`).then(r => r.ok ? r.json() : null).catch(() => null)
      : Promise.resolve(null);
    const beyerReq = histActive
      ? fetch(`/biome_beyer?lat=${lat}&lon=${lng}&year_ce=${beyerYearCe}`).then(r => r.ok ? r.json() : null).catch(() => null)
      : Promise.resolve(null);
    const hydeReq = histActive
      ? fetch(`/hyde_at?lat=${lat}&lon=${lng}&year_label=${activeHydeLabel()}`).then(r => r.ok ? r.json() : null).catch(() => null)
      : Promise.resolve(null);
    const r = await climReq;
    if (!r.ok) return;
    const data = await r.json();
    data.paleo_bio = await paleoReq;
    data.paleo_clim = await paleoClimReq;
    data.beyer = await beyerReq;
    data.hyde = await hydeReq;
    // Пере-рисовываем только таблицу — графики не трогаем.
    const ctxBox = document.getElementById('climatograph-context');
    if (ctxBox) {
      ctxBox.innerHTML = allLayersRows(data, lat) +
        `<div style="padding:2px 6px;color:#999;">📌 ${Math.abs(lat).toFixed(2)}° ${lat >= 0 ? 'N' : 'S'}, ${Math.abs(lng).toFixed(2)}° ${lng >= 0 ? 'E' : 'W'}</div>`;
      attachCtxRowTooltips(ctxBox);
    }
  } catch {}
}
map.on('dblclick', async (e) => {
  e.preventDefault();
  const { lat, lng } = e.lngLat;
  try {
    // Климатограф всегда из WorldClim (современный) — для стабильности графиков.
    // Если активна ЛЮБАЯ историческая подложка (paleo / paleo_biomes / hyde),
    // тянем все четыре палео-источника: bio, monthly клим, Beyer, HYDE.
    const histActive = ['paleo', 'paleo_biomes', 'hyde'].includes(bgLayer);
    const climReq = fetch(`/climatograph?lat=${lat}&lon=${lng}&era=${currentEra}`);
    const paleoReq = (histActive && paleoYearCe !== 1990)
      ? fetch(`/paleo_bio?lat=${lat}&lon=${lng}&year_ce=${paleoYearCe}`).then(r => r.ok ? r.json() : null).catch(() => null)
      : Promise.resolve(null);
    const paleoClimReq = (histActive && paleoYearCe !== 1990)
      ? fetch(`/climatograph?lat=${lat}&lon=${lng}&era=${currentEra}&year_ce=${paleoYearCe}`).then(r => r.ok ? r.json() : null).catch(() => null)
      : Promise.resolve(null);
    const beyerReq = histActive
      ? fetch(`/biome_beyer?lat=${lat}&lon=${lng}&year_ce=${beyerYearCe}`).then(r => r.ok ? r.json() : null).catch(() => null)
      : Promise.resolve(null);
    const hydeReq = histActive
      ? fetch(`/hyde_at?lat=${lat}&lon=${lng}&year_label=${activeHydeLabel()}`).then(r => r.ok ? r.json() : null).catch(() => null)
      : Promise.resolve(null);
    const r = await climReq;
    if (!r.ok) {
      alert('Климатограф недоступен (сервер вернул ' + r.status + ').');
      return;
    }
    const data = await r.json();
    data.paleo_bio = await paleoReq;
    data.paleo_clim = await paleoClimReq;
    data.beyer = await beyerReq;
    data.hyde = await hydeReq;
    lastClimPoint = { lat, lng };
    showClimatograph(data, lat, lng);
  } catch {
    alert('Климатограф недоступен. Сервер не запущен?');
  }
});

// Фиксированные глобальные шкалы для климатографа — для прямого сравнения точек.
// Покрывают типичный обитаемый диапазон. Экстремумы (Якутия −50, муссоны 400+)
// клипируются — фактические значения показаны в подписях как «факт XX..YY».
const CLIM_T_MIN = -40;   // °C
const CLIM_T_MAX = 30;
const CLIM_P_MAX = 200;   // мм/мес

// Цвета climatograph — Wong / IBM color-blind safe pair.
// Хорошо различимы при deuteranopia/protanopia/tritanopia.
const CLIM_COLOR_T = '#fe6100';   // тёплый оранжевый (T)
const CLIM_COLOR_P = '#648fff';   // светлый синий (P)
const CLIM_FG      = '#eaeaea';   // подписи и сетка на тёмном
const CLIM_GRID    = '#3a3a3a';

// Определяет индекс месяца (0..11) по координате курсора в canvas-системе.
// CCW от вершины: январь сверху, февраль слева-сверху и т. д.
function polarMonthAt(canvas, eventX, eventY) {
  const rect = canvas.getBoundingClientRect();
  const x = (eventX - rect.left) - canvas.width / 2;
  const y = (eventY - rect.top)  - canvas.height / 2;
  const dist = Math.sqrt(x * x + y * y);
  const rOuter = Math.min(canvas.width, canvas.height) / 2 - 30;
  const rInner = 25;
  // Hover-зона: от внутреннего круга до внешнего + 40 px (чтобы экстремумы тоже ловились)
  if (dist < rInner || dist > rOuter + 40) return { month: -1, dist };
  // ang(i) = -π/2 - i·π/6  →  -π/2 - angle = i·π/6  →  i = (-π/2 - angle)/(π/6)
  const angle = Math.atan2(y, x);
  let raw = (-Math.PI / 2 - angle) / (Math.PI / 6);
  raw = ((raw % 12) + 12) % 12;
  const month = Math.round(raw) % 12;
  return { month, dist };
}

function setupPolarInteractivity(canvas, t, p) {
  const tooltip = document.getElementById('polar-tooltip');
  const monthsRu = ['январь','февраль','март','апрель','май','июнь',
                    'июль','август','сентябрь','октябрь','ноябрь','декабрь'];
  let lastMonth = -1;

  canvas.onmousemove = (e) => {
    const { month } = polarMonthAt(canvas, e.clientX, e.clientY);
    if (month === lastMonth) {
      // Только обновим позицию tooltip
      if (month >= 0 && tooltip.style.display === 'block') {
        const rect = canvas.getBoundingClientRect();
        tooltip.style.left = (e.clientX - rect.left + 12) + 'px';
        tooltip.style.top  = (e.clientY - rect.top  + 12) + 'px';
      }
      return;
    }
    lastMonth = month;
    drawPolarClimatogram(canvas, t, p, month);
    if (month < 0) {
      tooltip.style.display = 'none';
      return;
    }
    const rect = canvas.getBoundingClientRect();
    tooltip.style.display = 'block';
    tooltip.style.left = (e.clientX - rect.left + 12) + 'px';
    tooltip.style.top  = (e.clientY - rect.top  + 12) + 'px';
    tooltip.innerHTML = `
      <div><strong>${monthsRu[month]}</strong></div>
      <div><span class="tt-t">T</span> ${t[month] != null ? t[month].toFixed(1) + ' °C' : '—'}</div>
      <div><span class="tt-p">P</span> ${p[month] != null ? p[month].toFixed(0) + ' мм' : '—'}</div>
    `;
  };
  canvas.onmouseleave = () => {
    lastMonth = -1;
    tooltip.style.display = 'none';
    drawPolarClimatogram(canvas, t, p, -1);
  };
}

function drawPolarClimatogram(canvas, t, p, highlightMonth = -1) {
  const ctx = canvas.getContext('2d');
  const W = canvas.width, H = canvas.height;
  // Прозрачная подложка — наследует фон попапа (нет полос/тонального несовпадения)
  ctx.clearRect(0, 0, W, H);
  const cx = W / 2, cy = H / 2;
  const rOuter = Math.min(W, H) / 2 - 30;
  const rInner = 25;
  const COLOR_T = CLIM_COLOR_T;
  const COLOR_P = CLIM_COLOR_P;
  const months = ['Я', 'Ф', 'М', 'А', 'М', 'И', 'И', 'А', 'С', 'О', 'Н', 'Д'];

  // Шкалы: одинаковые "опорные" границы для всех точек,
  // но значения могут выходить за rOuter — это сразу показывает экстремум.
  const tLow = CLIM_T_MIN, tHigh = CLIM_T_MAX, pMax = CLIM_P_MAX;
  const tToR = (v) => rInner + ((v - tLow) / (tHigh - tLow)) * (rOuter - rInner);
  const pToR = (v) => rInner + (v / pMax) * (rOuter - rInner);

  // Угол: январь = -90° (вверх), ПРОТИВ часовой стрелки
  const ang = (i) => (-Math.PI / 2) - (i * Math.PI / 6);

  // === Концентрические окружности и метки T (-20, -10, 0, 10, 20...)
  ctx.font = '9px -apple-system, system-ui, sans-serif';
  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  for (let v = tLow; v <= tHigh; v += 10) {
    const r = tToR(v);
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    ctx.strokeStyle = v === 0 ? '#666' : CLIM_GRID;
    ctx.lineWidth = v === 0 ? 1.2 : 0.7;
    ctx.stroke();
    ctx.fillStyle = COLOR_T;
    const yLabel = cy - r;
    ctx.fillText(`${v}°`, cx + 2, yLabel + 5);
  }

  // === Радиальные линии-разделители месяцев
  for (let i = 0; i < 12; i++) {
    const a = ang(i) - Math.PI / 12;
    ctx.beginPath();
    ctx.moveTo(cx + rInner * Math.cos(a), cy + rInner * Math.sin(a));
    ctx.lineTo(cx + rOuter * Math.cos(a), cy + rOuter * Math.sin(a));
    ctx.strokeStyle = CLIM_GRID;
    ctx.lineWidth = 0.5;
    ctx.stroke();
  }

  // === Осадки — секторные bars (заливка от центра).
  for (let i = 0; i < 12; i++) {
    const a = ang(i);
    const a0 = a + Math.PI / 12;
    const a1 = a - Math.PI / 12;
    const r = pToR(p[i]);
    ctx.beginPath();
    ctx.moveTo(cx + rInner * Math.cos(a0), cy + rInner * Math.sin(a0));
    ctx.arc(cx, cy, rInner, a0, a1, true);
    ctx.lineTo(cx + r * Math.cos(a1), cy + r * Math.sin(a1));
    ctx.arc(cx, cy, r, a1, a0, false);
    ctx.closePath();
    ctx.fillStyle = i === highlightMonth
      ? 'rgba(100, 143, 255, 0.85)'   // активный сектор — насыщеннее
      : 'rgba(100, 143, 255, 0.40)';
    ctx.fill();
  }

  // === Температура — замкнутый полигон по 12 точкам
  ctx.beginPath();
  for (let i = 0; i < 12; i++) {
    const a = ang(i);
    const r = tToR(t[i]);
    const x = cx + r * Math.cos(a);
    const y = cy + r * Math.sin(a);
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  }
  ctx.closePath();
  ctx.strokeStyle = COLOR_T;
  ctx.lineWidth = 2.5;
  ctx.stroke();
  // точки на полигоне — сплошные оранжевые
  for (let i = 0; i < 12; i++) {
    const a = ang(i);
    const r = tToR(t[i]);
    const x = cx + r * Math.cos(a);
    const y = cy + r * Math.sin(a);
    ctx.beginPath();
    ctx.arc(x, y, 3, 0, Math.PI * 2);
    ctx.fillStyle = COLOR_T;
    ctx.fill();
  }

  // === Подписи месяцев по периметру
  ctx.font = '600 12px -apple-system, system-ui, sans-serif';
  ctx.fillStyle = CLIM_FG;
  for (let i = 0; i < 12; i++) {
    const a = ang(i);
    const x = cx + (rOuter + 14) * Math.cos(a);
    const y = cy + (rOuter + 14) * Math.sin(a);
    ctx.fillText(months[i], x, y);
  }

  // === Подписи фиксированных шкал в углу
  const tThis = `${Math.min(...t).toFixed(0)}…${Math.max(...t).toFixed(0)}°C`;
  const pThis = `${Math.min(...p).toFixed(0)}…${Math.max(...p).toFixed(0)} мм`;
  ctx.font = '10px -apple-system, system-ui, sans-serif';
  ctx.textAlign = 'left';
  ctx.fillStyle = COLOR_P;
  ctx.fillText(`шкала P 0…${pMax} мм • факт ${pThis}`, 6, H - 6);
  ctx.fillStyle = COLOR_T;
  ctx.textAlign = 'right';
  ctx.fillText(`шкала T ${tLow}…${tHigh}°C • факт ${tThis}`, W - 6, H - 6);
}

function highlightBiome(ecoName) {
  const filter = ecoName ? ['==', ['get', 'ECO_NAME'], ecoName]
                         : ['==', ['get', 'ECO_NAME'], '__none__'];
  for (const lid of ['biome-highlight-fill', 'biome-highlight-line']) {
    if (map.getLayer(lid)) map.setFilter(lid, filter);
  }
}

// Кеппен-Гейгер классификация в точке (порт _classify_koppen из build_koppen.py).
// Принимает 12 значений T (°C) и P (мм) и широту; возвращает {code, label}.
// BIOME4 28 классов (Kaplan 2003) — короткие русские названия для правой панели.
const BEYER_LABELS = {
  0:  'нет данных / вода',
  1:  'троп. вечнозелёный лес',
  2:  'троп. полу-листопадный лес',
  3:  'троп. листопадный лес',
  4:  'умер. широколиственный',
  5:  'умер. хвойный',
  6:  'тёплый смешанный',
  7:  'прохл. смешанный',
  8:  'прохл. хвойный',
  9:  'холодный смешанный',
  10: 'тайга вечнозелёная',
  11: 'тайга листопадная',
  12: 'троп. саванна',
  13: 'троп. ксерофитный кустарник',
  14: 'умер. ксерофитный кустарник',
  15: 'жестколистное редколесье',
  16: 'умер. широколиств. саванна',
  17: 'хвойное редколесье',
  18: 'бореальный паркланд',
  19: 'троп. луга',
  20: 'умер. луга / степь',
  21: 'пустыня',
  22: 'степная тундра',
  23: 'кустарниковая тундра',
  24: 'карлик. кустарник тундры',
  25: 'стелющийся кустарник',
  26: 'подушечники / лишайники',
  27: 'обнажения',
  28: 'ледник',
};

// Интерпретации Δ (палео − сейчас) для тултипа на ячейке дельты.
// Цель: помочь оценить, насколько изменение значимо для хозяйства/расселения.
const DELTA_INTERPRETATION = {
  'climate:bio_1':    'ΔT за год:\n• ±1 °C — естеств. вариативность\n• ±3 °C — ощутимо для с/х; граница климат-зон сдвигается ~300 км\n• ±5 °C — смена биома, крупные миграции\n• ±7-10 °C — ледниковая шкала (LGM Москва −7 °C)',
  'climate:tavg_01':  'ΔT января:\n• ±2 °C — смягчение/обострение зимы, снежный покров\n• ±5 °C — переход морской↔континентальный режим\n• ±10 °C — тундра↔степь, граница оленеводства',
  'climate:tavg_07':  'ΔT июля:\n• ±1 °C — вегетация ±15 дней\n• ±3 °C — появление/исчезновение зерновых\n• ±5 °C — смена биома (тайга↔смешанные леса)',
  'climate:bio_7':    'Δ годовой размах T:\n• ±5 °C — эффект океана/континента\n• ±15 °C — переход морской ↔ резко-континентальный\n  (необходимость зимник/летник)',
  'climate:bio_12':   'ΔP за год:\n• ±100 мм — ощутимо\n• ±300 мм — смена зоны (степь↔лесостепь)\n• ±500 мм — трансформация ландшафта (Зелёный Сахара)',
  'climate:prec_07':  'ΔP июля:\n• ±20 мм — критично для богарных зерновых\n• ±50 мм — смена муссонного режима',
  'climate:bio_13':   'Δ пик дождей: индикатор муссонной/западной циркуляции.\n• ±50 мм/мес — смена режима',
  'climate:bio_14':   'Δ сухого месяца:\n• 0 → 30 мм — появление возможности богары\n• 30 → 0 — ужесточение сухого сезона',
  'climate:bio_15':   'Δ сезонности P (CV %):\n• ±20 % — смена режима (муссонный↔равномерный)',
  'climate:veg_days': 'Δ вегет. периода:\n• ±15 дн — скороспелость, выбор культур\n• ±30 дн — смена с/х потенциала\n• ±60 дн — фундаментальный сдвиг (рожь↔пшеница)',
  'climate:aridity':  'Δ аридности (P/PET):\n• ±0.2 — переход кочевое↔оседлое\n• >0.5 — смена ландшафтного типа',
  'climate:elevation':'Высота: за тысячи лет почти не меняется (Δ ≈ 0); сильные значения — артефакт сэмплинга.',
  'climate:slope':    'Крутизна склона: стационарный геоморф. параметр; Δ = 0.',
  'hyde:popd':        'Δ населения:\n• ±5 чел/км² — демографический сдвиг\n• ±20 — индустриализация / урбанизация',
  'hyde:cropland':    'Δ пашни (км² на ячейку 5\'):\n• ±10 — региональное освоение/забрасывание\n• десятки — масштаб неолитизации/коллективизации',
  'hyde:grazing':     'Δ пастбищ:\n• ±10 км² — смена баланса земледелие/скотоводство',
};

const KOPPEN_TABLE = {
  1:  { code: 'Af',  ru: 'влажный тропический' },
  2:  { code: 'Am',  ru: 'муссонный' },
  3:  { code: 'Aw',  ru: 'саванна (сух. зима)' },
  4:  { code: 'As',  ru: 'саванна (сух. лето)' },
  5:  { code: 'BWh', ru: 'жаркая пустыня' },
  6:  { code: 'BWk', ru: 'холодная пустыня' },
  7:  { code: 'BSh', ru: 'жаркая степь' },
  8:  { code: 'BSk', ru: 'холодная степь' },
  9:  { code: 'Csa', ru: 'средиземн., жаркое лето' },
  10: { code: 'Csb', ru: 'средиземн., прохл. лето' },
  11: { code: 'Csc', ru: 'средиземн., холод. лето' },
  12: { code: 'Cwa', ru: 'субтроп. сух. зима, жарк. лето' },
  13: { code: 'Cwb', ru: 'субтроп. сух. зима, прохл. лето' },
  14: { code: 'Cwc', ru: 'субтроп. сух. зима, холод. лето' },
  15: { code: 'Cfa', ru: 'влажный субтропический' },
  16: { code: 'Cfb', ru: 'океанический' },
  17: { code: 'Cfc', ru: 'субполярный океанический' },
  18: { code: 'Dsa', ru: 'конт. сух. лето, жарк.' },
  19: { code: 'Dsb', ru: 'конт. сух. лето, прохл.' },
  20: { code: 'Dsc', ru: 'конт. сух. лето, холод.' },
  21: { code: 'Dsd', ru: 'конт. сух. лето, оч. холод.' },
  22: { code: 'Dwa', ru: 'конт. сух. зима, жарк. лето' },
  23: { code: 'Dwb', ru: 'конт. сух. зима, прохл. лето' },
  24: { code: 'Dwc', ru: 'субарктич., сух. зима' },
  25: { code: 'Dwd', ru: 'субарктич., оч. холод. зима' },
  26: { code: 'Dfa', ru: 'конт. влажн., жарк. лето' },
  27: { code: 'Dfb', ru: 'конт. влажн., прохл. лето' },
  28: { code: 'Dfc', ru: 'субарктический' },
  29: { code: 'Dfd', ru: 'субарктич., оч. холод. зима' },
  30: { code: 'ET',  ru: 'тундра' },
  31: { code: 'EF',  ru: 'ледяная пустыня' },
};
function classifyKoppen(t, p, lat) {
  if (!t || !p || t.length !== 12 || p.length !== 12) return null;
  if (t.some(v => v == null) || p.some(v => v == null)) return null;
  const tMin = Math.min(...t), tMax = Math.max(...t);
  const tAvg = t.reduce((a, b) => a + b, 0) / 12;
  const nT10 = t.filter(v => v >= 10).length;
  const pYear = p.reduce((a, b) => a + b, 0);
  const pMin = Math.min(...p);
  // Лето: апр-сен (m=3..8) для С.П., иначе наоборот.
  const summerMask = [];
  for (let m = 0; m < 12; m++) {
    const inAprSep = m >= 3 && m <= 8;
    summerMask.push(lat >= 0 ? inAprSep : !inAprSep);
  }
  let pSummer = 0, pWinter = 0;
  let pSummerMin = Infinity, pWinterMin = Infinity;
  let pSummerMax = -Infinity, pWinterMax = -Infinity;
  for (let m = 0; m < 12; m++) {
    if (summerMask[m]) {
      pSummer += p[m];
      pSummerMin = Math.min(pSummerMin, p[m]);
      pSummerMax = Math.max(pSummerMax, p[m]);
    } else {
      pWinter += p[m];
      pWinterMin = Math.min(pWinterMin, p[m]);
      pWinterMax = Math.max(pWinterMax, p[m]);
    }
  }
  const summerShare = pYear > 0 ? pSummer / pYear : 0;
  const pThresh = summerShare >= 0.7 ? 20 * tAvg + 280
                : summerShare <= 0.3 ? 20 * tAvg
                                     : 20 * tAvg + 140;
  let code = 0;
  // B (сухой) — первым
  if (pYear < pThresh) {
    const isBW = pYear < 0.5 * pThresh;
    const isH = tAvg >= 18;
    code = isBW ? (isH ? 5 : 6) : (isH ? 7 : 8);
  }
  // A (тропический)
  else if (tMin >= 18) {
    if (pMin >= 60) code = 1;                                   // Af
    else if (pMin >= 100 - pYear / 25) code = 2;                // Am
    else if (pWinterMin < pSummerMin) code = 3;                 // Aw
    else code = 4;                                              // As
  }
  // C (умеренный)
  else if (tMin > -3 && tMin < 18 && tMax >= 10) {
    const isCs = pSummerMin < 30 && pSummerMin < pWinterMax / 3;
    const isCw = !isCs && pSummerMax >= 10 * pWinterMin;
    const a = tMax >= 22, b = !a && nT10 >= 4, c = !a && !b;
    if (isCs) code = a ? 9 : (b ? 10 : 11);
    else if (isCw) code = a ? 12 : (b ? 13 : 14);
    else code = a ? 15 : (b ? 16 : 17);
  }
  // D (континентальный)
  else if (tMin <= -3 && tMax >= 10) {
    const isDs = pSummerMin < 30 && pSummerMin < pWinterMax / 3;
    const isDw = !isDs && pSummerMax >= 10 * pWinterMin;
    const a = tMax >= 22, b = !a && nT10 >= 4, c = !a && !b;
    const d = tMin < -38;
    if (isDs) code = d ? 21 : (a ? 18 : (b ? 19 : 20));
    else if (isDw) code = d ? 25 : (a ? 22 : (b ? 23 : 24));
    else code = d ? 29 : (a ? 26 : (b ? 27 : 28));
  }
  // E (полярный)
  else if (tMax < 10) code = tMax >= 0 ? 30 : 31;
  return code ? KOPPEN_TABLE[code] : null;
}

// Сводка значений в точке: компактная двухколоночная таблица с группами.
// Активная подложка выделяется жёлтым; null значения показываются прочерком,
// чтобы строки не исчезали при переключении (панель не «прыгает»).
function allLayersRows(data, lat) {
  const fmt = (v, d = 1, u = '') => v == null ? '—' : `${(+v).toFixed(d)}${u}`;
  const fmtInt = (v, u = '') => v == null ? '—' : `${Math.round(+v)}${u}`;
  const t = data.t_celsius || [], p = data.p_mm || [];
  const validT = t.filter(x => x != null);
  const validP = p.filter(x => x != null);
  const koppen = classifyKoppen(t, p, lat);
  // Палео-Кеппен и месячные значения из data.paleo_clim (если запрошено).
  const paleoClim = data.paleo_clim;
  const paleoKoppen = paleoClim
    ? classifyKoppen(paleoClim.t_celsius, paleoClim.p_mm, lat)
    : null;
  const pT = paleoClim ? paleoClim.t_celsius || [] : [];
  const pP = paleoClim ? paleoClim.p_mm || [] : [];
  const pTValid = pT.filter(x => x != null);
  const pPValid = pP.filter(x => x != null);
  let pPCV = null;
  if (pPValid.length) {
    const m = pPValid.reduce((a, b) => a + b, 0) / pPValid.length;
    if (m > 0) {
      const sd = Math.sqrt(pPValid.reduce((a, b) => a + (b - m) ** 2, 0) / pPValid.length);
      pPCV = 100 * sd / m;
    }
  }
  const pVegDays = pTValid.length === 12
    ? pTValid.filter(x => x > 5).length * 30
    : null;
  const biome = data.biome;
  const biomeRu = biome ? (BIOME_LABELS[parseInt(biome.biome_num, 10)] || biome.biome_name || '?') : null;
  let pCV = null;
  if (validP.length) {
    const mean = validP.reduce((a, b) => a + b, 0) / validP.length;
    if (mean > 0) {
      const std = Math.sqrt(validP.reduce((a, b) => a + (b - mean) ** 2, 0) / validP.length);
      pCV = 100 * std / mean;
    }
  }
  // Палео-bio: 4 переменные в той же точке для другого среза времени.
  const pb = data.paleo_bio || null;
  // Палео-колонка показывается, если хоть один источник дал данные:
  // CHELSA bio (палеоклимат) или Beyer (палеобиомы).
  const paleoOn = !!pb || !!(data.beyer && data.beyer.biome_code != null);
  const paleoYr = pb && pb.year_ce != null
    ? pb.year_ce
    : (data.beyer && data.beyer.year_ce != null ? data.beyer.year_ce : null);
  const sections = [
    { title: 'биом', rows: [
      { key: 'biomes',             icon: '🌿', label: 'тип',
        value: biomeRu,
        paleo: data.beyer && data.beyer.biome_code != null
          ? (BEYER_LABELS[data.beyer.biome_code] || `BIOME4 ${data.beyer.biome_code}`)
          : null,
        mergeValueCols: true },
      { key: 'biomes',             icon: '🌳', label: 'экорегион',
        value: biome ? biome.eco_name : null, mergeValueCols: true },
    ]},
    { title: 'температура', rows: [
      { key: 'climate:koppen',     icon: '🗺', label: 'Кеппен',
        value: koppen ? `${koppen.code} — ${koppen.ru}` : null,
        paleo: paleoKoppen ? `${paleoKoppen.code} — ${paleoKoppen.ru}` : null,
        mergeValueCols: true },
      { key: 'climate:bio_1',      icon: '🌡', label: 'ср. за год',    value: data.bio_1 != null ? fmt(data.bio_1, 1, ' °C') : null,
        paleo: pb && pb.bio_1 != null ? fmt(pb.bio_1, 1, ' °C') : null },
      { key: 'climate:tavg_01',    icon: '❄',  label: 'январь',
        value: t.length ? fmt(t[0], 1, ' °C') : null,
        paleo: pT.length && pT[0] != null ? fmt(pT[0], 1, ' °C') : null },
      { key: 'climate:tavg_07',    icon: '☀',  label: 'июль',
        value: t.length ? fmt(t[6], 1, ' °C') : null,
        paleo: pT.length && pT[6] != null ? fmt(pT[6], 1, ' °C') : null },
      { key: 'climate:bio_7',      icon: '↕',  label: 'размах',
        value: validT.length ? fmt(Math.max(...validT) - Math.min(...validT), 1, ' °C') : null,
        paleo: pTValid.length ? fmt(Math.max(...pTValid) - Math.min(...pTValid), 1, ' °C') : null },
      { key: 'climate:bio_4',      icon: '〰', label: 'сезонность T',   value: null,
        paleo: pb && pb.bio_4 != null ? fmtInt(pb.bio_4) : null,
        // bio_4 не показываем для современного — в чипах его нет, поэтому
        // строку оставляем только когда есть палео-значение.
        skipIfNoPaleo: true },
      { key: 'climate:veg_days',   icon: '🌱', label: 'вегет. период',
        value: data.veg_days != null ? fmtInt(data.veg_days, ' дн.') : null,
        paleo: pVegDays != null ? fmtInt(pVegDays, ' дн.') : null },
    ]},
    { title: 'осадки', rows: [
      { key: 'climate:bio_12',     icon: '💧', label: '∑ за год',      value: data.bio_12 != null ? fmtInt(data.bio_12, ' мм') : null,
        paleo: pb && pb.bio_12 != null ? fmtInt(pb.bio_12, ' мм') : null },
      { key: 'climate:prec_07',    icon: '🌧', label: 'июль',
        value: p.length ? fmtInt(p[6], ' мм') : null,
        paleo: pP.length && pP[6] != null ? fmtInt(pP[6], ' мм') : null },
      { key: 'climate:bio_13',     icon: '🌊', label: 'пик дождей',
        value: validP.length ? fmtInt(Math.max(...validP), ' мм') : null,
        paleo: pPValid.length ? fmtInt(Math.max(...pPValid), ' мм') : null },
      { key: 'climate:bio_14',     icon: '🏜', label: 'сухой мес.',
        value: validP.length ? fmtInt(Math.min(...validP), ' мм') : null,
        paleo: pPValid.length ? fmtInt(Math.min(...pPValid), ' мм') : null },
      { key: 'climate:bio_15',     icon: '〰', label: 'сезонность P',
        value: pCV != null ? fmtInt(pCV, ' %') : null,
        paleo: pPCV != null ? fmtInt(pPCV, ' %') : (pb && pb.bio_15 != null ? fmtInt(pb.bio_15, ' %') : null) },
      { key: 'climate:aridity',    icon: '💨', label: 'аридность',     value: data.aridity != null ? fmt(data.aridity, 2) : null },
    ]},
    { title: 'рельеф · почва', rows: [
      { key: 'climate:elevation',  icon: '⛰',  label: 'высота',        value: data.elevation_m != null ? fmtInt(data.elevation_m, ' м') : null },
      { key: 'climate:slope',      icon: '📐', label: 'крутизна',      value: data.slope_deg != null ? fmt(data.slope_deg, 1, ' °') : null },
      { key: 'climate:soiltype',   icon: '🧱', label: 'почва',
        value: data.soil_name || (data.soil_code != null ? `WRB ${data.soil_code}` : null),
        mergeValueCols: true },
    ]},
    ...(data.hyde ? [{ title: `землепользование · HYDE (${data.hyde.year_label || ''})`, rows: [
      { key: 'hyde:popd',     icon: '👥', label: 'население',
        value: data.hyde.popd != null ? `${fmt(data.hyde.popd, 1)} чел/км²` : null },
      // cropland и grazing в HYDE 3.3 — км² на 5' ячейку (≈85·cos(lat) км²).
      { key: 'hyde:cropland', icon: '🌾', label: 'пашня',
        value: data.hyde.cropland != null ? `${fmt(data.hyde.cropland, 1)} км²` : null },
      { key: 'hyde:grazing',  icon: '🐑', label: 'пастбища',
        value: data.hyde.grazing != null ? `${fmt(data.hyde.grazing, 1)} км²` : null },
    ]}] : []),
  ];
  // Активный ключ
  const activeKey =
    bgLayer === 'climate' || bgLayer === 'paleo' ? `climate:${currentLayer}`
    : bgLayer === 'biomes' ? 'biomes'
    : null;

  // table-layout:fixed + colgroup → колонки не двигаются при смене значений.
  // Палео-режим: 5 столбцов (icon, label, палео, сейчас, Δ).
  const ncol = paleoOn ? 5 : 3;
  let html = '<table style="width:100%;border-collapse:collapse;font-size:12px;table-layout:fixed;">';
  if (paleoOn) {
    html += '<colgroup>' +
            '<col style="width:22px">' +
            '<col style="width:80px">' +
            '<col>' +
            '<col>' +
            '<col style="width:54px">' +
            '</colgroup>';
  } else {
    html += '<colgroup>' +
            '<col style="width:22px">' +
            '<col style="width:108px">' +
            '<col>' +
            '</colgroup>';
  }
  if (paleoOn) {
    const yrLabel = paleoYr != null
      ? (paleoYr < 0 ? `${-paleoYr} BCE` : `${paleoYr} CE`)
      : 'палео';
    html += `<tr><td></td><td></td>` +
            `<td style="padding:0 0 2px;color:#7eb8ff;font-size:10px;">${yrLabel}</td>` +
            `<td style="padding:0 0 2px;color:#888;font-size:10px;">сейчас</td>` +
            `<td style="padding:0 0 2px;color:#888;font-size:10px;text-align:right;">Δ</td></tr>`;
  }
  // Парсим первое число из строки 'X.Y unit'.
  const parseNum = (s) => {
    if (s == null) return null;
    const m = String(s).match(/-?\d+(?:[.,]\d+)?/);
    return m ? parseFloat(m[0].replace(',', '.')) : null;
  };
  let firstSection = true;
  for (const sec of sections) {
    const headerBorder = firstSection ? '' : 'border-top:1px solid #3a3a3a;';
    html += `<tr><th colspan="${ncol}" style="text-align:left;color:#888;font-size:10px;text-transform:uppercase;letter-spacing:0.6px;padding:8px 0 2px;font-weight:600;${headerBorder}">${sec.title}</th></tr>`;
    firstSection = false;
    for (const r of sec.rows) {
      if (r.skipIfNoPaleo && !(paleoOn && r.paleo != null)) continue;
      const isActive = r.key === activeKey;
      const rowDivider = 'border-bottom:1px solid rgba(255,255,255,0.04);';
      const trStyle = isActive
        ? 'background:rgba(246,193,75,0.18);box-shadow:inset 3px 0 0 #f6c14b;' + rowDivider
        : rowDivider;
      const lblColor = isActive ? '#f6c14b' : '#999';
      const valColor = isActive ? '#fff' : '#e6e6e6';
      const valWeight = isActive ? 600 : 400;
      const valText = r.value != null ? r.value : '<span style="color:#666;">—</span>';
      let row = `<tr class="ctx-row" data-key="${r.key}" style="${trStyle}">` +
                `<td style="padding:2px 0;text-align:left;opacity:0.85;">${r.icon || ''}</td>` +
                `<td style="padding:2px 8px 2px 0;color:${lblColor};text-align:left;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${r.label}</td>`;
      // Длинное значение → одна широкая ячейка через всю ширину value-колонок.
      // Когда есть палео-значение — две строки; иначе одна.
      if (r.mergeValueCols) {
        // Длинное значение → одна широкая ячейка через все value-колонки (до Δ).
        const colspanCount = paleoOn ? 3 : 1;
        let cellContent;
        if (paleoOn && (r.paleo != null || r.key === 'climate:koppen')) {
          const linePaleo = r.paleo != null
            ? `<div><span style="color:#888;">палео:</span>&nbsp;&nbsp;<span style="color:#7eb8ff;font-weight:${valWeight};">${r.paleo}</span></div>`
            : `<div><span style="color:#888;">палео:</span>&nbsp;&nbsp;<span style="color:#555;">—</span></div>`;
          const lineNow = `<div><span style="color:#888;">сейчас:</span> <span style="color:${valColor};font-weight:${valWeight};">${valText}</span></div>`;
          cellContent = linePaleo + lineNow;
        } else {
          cellContent = `<span style="color:${valColor};font-weight:${valWeight};">${valText}</span>`;
        }
        row += `<td colspan="${colspanCount}" style="padding:2px 0;text-align:left;word-break:break-word;line-height:1.35;">${cellContent}</td>`;
      } else {
        if (paleoOn) {
          const pVal = r.paleo != null
            ? `<span style="color:#7eb8ff;font-weight:${valWeight};">${r.paleo}</span>`
            : '<span style="color:#555;">—</span>';
          row += `<td style="padding:2px 4px 2px 0;text-align:left;word-break:break-word;">${pVal}</td>`;
        }
        row += `<td style="padding:2px 0;color:${valColor};font-weight:${valWeight};text-align:left;word-break:break-word;">${valText}</td>`;
        if (paleoOn) {
          // Δ = сейчас − палео. Положительная → сейчас больше/теплее/влажнее.
          // Цвета: + красный (сейчас выросло), − голубой (сейчас уменьшилось).
          const numNow = parseNum(r.value);
          const numPaleo = parseNum(r.paleo);
          let dCell = '<span style="color:#555;">—</span>';
          if (numNow != null && numPaleo != null) {
            const d = numNow - numPaleo;
            const sign = d > 0 ? '+' : '';
            const color = Math.abs(d) < 1e-9 ? '#888' : (d > 0 ? '#fe9b6e' : '#7eb8ff');
            const fmtD = Math.abs(d) >= 100 ? d.toFixed(0)
                                            : d.toFixed(1);
            dCell = `<span style="color:${color};">${sign}${fmtD}</span>`;
          }
          row += `<td style="padding:2px 0 2px 4px;text-align:right;font-size:11px;">${dCell}</td>`;
        }
      }
      row += `</tr>`;
      html += row;
    }
  }
  html += '</table>';
  return html;
}

// Вешает tooltip-описания на строки таблицы. data-key вида 'climate:bio_1' /
// 'biomes' маппится в LAYER_DESCRIPTIONS (ключ после двоеточия для climate-vars).
function attachCtxRowTooltips(ctxBox) {
  const tooltip = document.getElementById('hover-tooltip');
  if (!tooltip) return;
  ctxBox.onmouseover = (e) => {
    const row = e.target.closest('.ctx-row');
    if (!row) return;
    const key = row.dataset.key;
    const lookupKey = key && key.includes(':') ? key.split(':')[1] : key;
    const desc = LAYER_DESCRIPTIONS[lookupKey];
    const deltaInterp = DELTA_INTERPRETATION[key];
    if (!desc && !deltaInterp) { tooltip.style.display = 'none'; return; }
    // Объединяем описание + Δ-интерпретацию в одном тултипе.
    let text = desc || '';
    if (deltaInterp) {
      if (text) text += '\n\n────────\n';
      text += deltaInterp;
    }
    tooltip.textContent = text;
    tooltip.style.display = 'block';
    // Позиционируем слева от климатограф-панели, не от строки —
    // даёт стабильный отступ независимо от длины контента.
    const r = row.getBoundingClientRect();
    const cgRect = document.getElementById('climatograph').getBoundingClientRect();
    const tw = tooltip.offsetWidth || 320;
    const th = tooltip.offsetHeight || 100;
    const gap = 16;
    let left = cgRect.left - tw - gap;
    if (left < 8) left = cgRect.right + gap;
    // Привязка по вертикали к строке, но обрезать в пределах окна.
    let top = r.top + window.scrollY;
    const maxTop = window.innerHeight - th - 8;
    if (top > maxTop) top = Math.max(8, maxTop);
    tooltip.style.left = left + 'px';
    tooltip.style.top = top + 'px';
  };
  ctxBox.onmouseleave = () => { tooltip.style.display = 'none'; };
}

function showClimatograph(data, lat, lng) {
  const el = document.getElementById('climatograph');
  el.style.display = 'block';
  document.getElementById('climatograph-title').textContent = 'Климат в точке';
  // Подсветка экорегиона на карте.
  highlightBiome(data.biome ? data.biome.eco_name : null);
  // Сводная панель: регион, биом, рельеф, почва, био-индексы (берём из
  // расширенного /climatograph endpoint).
  const fmt = (v, digits = 1, unit = '') => v == null ? '—' : `${(+v).toFixed(digits)}${unit}`;
  const fmtInt = (v, unit = '') => v == null ? '—' : `${Math.round(+v)}${unit}`;
  const ctxBox = document.getElementById('climatograph-context');
  if (ctxBox) {
    // Список значений всех подложек в точке; активная выделена жёлтым.
    ctxBox.innerHTML = allLayersRows(data, lat) +
      `<div style="padding:2px 6px;color:#999;">📌 ${Math.abs(lat).toFixed(2)}° ${lat >= 0 ? 'N' : 'S'}, ${Math.abs(lng).toFixed(2)}° ${lng >= 0 ? 'E' : 'W'}</div>`;
    attachCtxRowTooltips(ctxBox);
  }
  document.getElementById('climatograph-source').textContent = data.source || '';
  const ctx = document.getElementById('climatograph-canvas').getContext('2d');
  if (climatographChart) climatographChart.destroy();
  Chart.defaults.color = CLIM_FG;
  Chart.defaults.borderColor = CLIM_GRID;
  Chart.defaults.backgroundColor = '#1a1a1a';
  // Круговой климатограф + интерактивные сектора
  const polarCanvas = document.getElementById('climatograph-polar');
  if (polarCanvas) {
    drawPolarClimatogram(polarCanvas, data.t_celsius, data.p_mm);
    setupPolarInteractivity(polarCanvas, data.t_celsius, data.p_mm);
  }
  const COLOR_T = CLIM_COLOR_T;
  const COLOR_P = CLIM_COLOR_P;
  // Усы P±σ поверх осадков (классические error-bars).
  const precipErrorBars = {
    id: 'precipErrorBars',
    afterDatasetsDraw(chart) {
      if (!data.p_std || !data.p_std.some(v => v != null)) return;
      const ds = chart.data.datasets.find(d => d.label === 'Осадки');
      if (!ds) return;
      const idx = chart.data.datasets.indexOf(ds);
      const meta = chart.getDatasetMeta(idx);
      const yScale = chart.scales[ds.yAxisID];
      const c = chart.ctx;
      c.save();
      c.strokeStyle = 'rgba(140,180,255,0.85)';
      c.lineWidth = 1.4;
      const cap = 4;  // длина горизонтальной засечки
      meta.data.forEach((bar, i) => {
        const v = ds.data[i];
        const std = data.p_std[i];
        if (v == null || std == null) return;
        const x = bar.x;
        const yTop = yScale.getPixelForValue(v + std);
        const yBot = yScale.getPixelForValue(Math.max(v - std, 0));
        c.beginPath();
        c.moveTo(x, yTop); c.lineTo(x, yBot);
        c.moveTo(x - cap, yTop); c.lineTo(x + cap, yTop);
        c.moveTo(x - cap, yBot); c.lineTo(x + cap, yBot);
        c.stroke();
      });
      c.restore();
    },
  };

  // Подписи значений T над точками
  const tempLabels = {
    id: 'tempLabels',
    afterDatasetsDraw(chart) {
      // Найти именно «Температура», а не служебные T+σ / T−σ
      // (которые тоже yAxisID === 't').
      const ds = chart.data.datasets.find(d => d.label === 'Температура');
      if (!ds) return;
      const meta = chart.getDatasetMeta(chart.data.datasets.indexOf(ds));
      const c = chart.ctx;
      c.save();
      c.font = '600 10px -apple-system, system-ui, sans-serif';
      c.textAlign = 'center';
      c.textBaseline = 'bottom';
      meta.data.forEach((point, i) => {
        const v = ds.data[i];
        if (v == null) return;
        const text = v.toFixed(0);
        const x = point.x;
        const y = point.y - 8;
        c.fillStyle = COLOR_T;
        c.fillText(text, x, y);
      });
      c.restore();
    },
  };
  climatographChart = new Chart(ctx, {
    data: {
      labels: ['1', '2', '3', '4', '5', '6', '7', '8', '9', '10', '11', '12'],
      datasets: [
        {
          type: 'bar',
          label: 'Осадки',
          data: data.p_mm,
          backgroundColor: COLOR_P,
          borderColor: COLOR_P,
          yAxisID: 'p',
          order: 2,
        },
        // P±σ рисуется кастомным плагином `precipErrorBars` ниже
        // (классические усы с засечками поверх каждого bar).
        // T-band mean ± σ как заштрихованная зона
        ...(data.t_std && data.t_std.some(v => v != null) ? [{
          type: 'line',
          label: 'T + σ',
          data: data.t_celsius.map((v, i) => v != null && data.t_std[i] != null ? v + data.t_std[i] : null),
          borderColor: 'rgba(254,97,0,0.0)',
          backgroundColor: 'rgba(254,97,0,0.18)',
          fill: '+1',  // fill до следующего dataset (T - σ)
          pointRadius: 0,
          yAxisID: 't',
          tension: 0.3,
          order: 0,
        }, {
          type: 'line',
          label: 'T − σ',
          data: data.t_celsius.map((v, i) => v != null && data.t_std[i] != null ? v - data.t_std[i] : null),
          borderColor: 'rgba(254,97,0,0.0)',
          backgroundColor: 'rgba(254,97,0,0.0)',
          pointRadius: 0,
          yAxisID: 't',
          tension: 0.3,
          order: 0,
        }] : []),
        {
          type: 'line',
          label: 'Температура',
          data: data.t_celsius,
          borderColor: COLOR_T,
          backgroundColor: COLOR_T,
          borderWidth: 2.5,
          pointRadius: 3.5,
          pointBackgroundColor: COLOR_T,
          pointBorderColor: COLOR_T,
          pointBorderWidth: 0,
          yAxisID: 't',
          tension: 0.3,
          order: 1,
        },
      ],
    },
    options: {
      responsive: false,
      animation: false,
      scales: {
        p: {
          type: 'linear', position: 'left',
          // suggestedMin/Max — глобальные ориентиры, но если данные выходят —
          // ось расширяется автоматически (нет жёсткого clip).
          suggestedMin: 0, suggestedMax: CLIM_P_MAX,
          title:  { display: true, text: 'осадки, мм',     color: COLOR_P, font: { weight: '600', size: 12 } },
          ticks:  { color: COLOR_P, font: { weight: '500' } },
          grid:   { color: 'rgba(100,143,255,0.20)' },
          border: { color: COLOR_P, width: 2 },
        },
        t: {
          type: 'linear', position: 'right',
          suggestedMin: CLIM_T_MIN, suggestedMax: CLIM_T_MAX,
          title:  { display: true, text: 'температура, °C', color: COLOR_T, font: { weight: '600', size: 12 } },
          ticks:  { color: COLOR_T, font: { weight: '500' } },
          grid:   { drawOnChartArea: false },
          border: { color: COLOR_T, width: 2 },
        },
        x: { ticks: { color: CLIM_FG, font: { weight: '600' } }, grid: { color: CLIM_GRID } },
      },
      plugins: {
        legend: {
          position: 'top',
          labels: {
            color: CLIM_FG,
            font: { weight: '600' },
            generateLabels: (chart) =>
              chart.data.datasets
                .filter(ds => ds.label === 'Температура' || ds.label === 'Осадки')
                .map((ds, i) => ({
                  text: ds.label + (ds.yAxisID === 't' ? ', °C' : ', мм'),
                  fillStyle: ds.backgroundColor,
                  strokeStyle: ds.borderColor,
                  lineWidth: 0,
                  fontColor: ds.yAxisID === 't' ? COLOR_T : COLOR_P,
                  datasetIndex: chart.data.datasets.indexOf(ds),
                })),
          },
        },
        tooltip: {
          mode: 'index',
          intersect: false,
          // Служебные датасеты T±σ — band; в tooltip только Темп и
          // Осадки. ±σ добавляется в текст label-callback'ом.
          filter: (item) => {
            const lbl = item.dataset.label;
            return lbl === 'Температура' || lbl === 'Осадки';
          },
          callbacks: {
            label: (ctx) => {
              const i = ctx.dataIndex;
              const v = ctx.parsed.y;
              const unit = ctx.dataset.yAxisID === 't' ? ' °C' : ' мм';
              const stdArr = ctx.dataset.yAxisID === 't' ? data.t_std : data.p_std;
              const std = (stdArr && stdArr[i] != null) ? ` ±${stdArr[i].toFixed(1)}` : '';
              return ctx.dataset.label + ': ' + (v == null ? '—' : v.toFixed(1)) + std + unit;
            },
          },
        },
      },
    },
    plugins: [tempLabels, precipErrorBars],
  });
}

// Иконки-стрелки для symbol-on-line layers. Demotiles glyphs не содержат
// глифов U+2192 (→) / U+25B6 (▶), поэтому стрелки рендерятся через
// icon-image: каждая иконка — это PNG, нарисованный в canvas из SVG.
// Цвета для разных категорий маршрутов запекаются в иконку (без SDF —
// не нужно tinting, разнообразия 7 иконок достаточно).
async function addArrowIcon(name, color) {
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="24" height="20" viewBox="0 0 24 20">
    <path d="M2 10 L18 10 M11 3 L20 10 L11 17"
          stroke="${color}" stroke-width="3.2" fill="none"
          stroke-linecap="round" stroke-linejoin="round"
          paint-order="stroke"/>
    <path d="M2 10 L18 10 M11 3 L20 10 L11 17"
          stroke="white" stroke-width="1.0" fill="none"
          stroke-linecap="round" stroke-linejoin="round"/>
  </svg>`;
  const blob = new Blob([svg], {type: 'image/svg+xml'});
  const url = URL.createObjectURL(blob);
  const img = await new Promise((resolve, reject) => {
    const i = new Image(48, 40);
    i.onload  = () => resolve(i);
    i.onerror = reject;
    i.src = url;
  });
  // 2× для retina, чтобы при icon-size=1 рендерилось 24×20 на экране.
  const c = document.createElement('canvas');
  c.width = 48; c.height = 40;
  const ctx = c.getContext('2d');
  ctx.drawImage(img, 0, 0, 48, 40);
  const data = ctx.getImageData(0, 0, 48, 40);
  if (map.hasImage(name)) map.removeImage(name);
  map.addImage(name, data, { pixelRatio: 2 });
  URL.revokeObjectURL(url);
}

async function loadArrowIcons() {
  await Promise.all([
    addArrowIcon('arrow-river',          '#1c4a6e'),  // тёмно-синий
    addArrowIcon('arrow-nomadic',        '#c1121f'),  // красный
    addArrowIcon('arrow-maritime-trade', '#1f78b4'),  // синий
    addArrowIcon('arrow-maritime-colon', '#33a02c'),  // зелёный
    addArrowIcon('arrow-maritime-explor','#ff7f00'),  // оранжевый
    addArrowIcon('arrow-maritime-raid',  '#c1121f'),  // красный
    addArrowIcon('arrow-maritime-mil',   '#6a3d9a'),  // фиолетовый
  ]);
}

// 11. Старт
map.on('load', async () => {
  await loadArrowIcons();
  await Promise.all([loadChronologies(), loadTimeAxis()]);
  buildCultureList();
  addHeatmapLayers();
  applyFilters();
  // По умолчанию подложка выключена — чистая карта для разведки.
  bgLayer = 'none';
  document.getElementById('koppen-legend').style.display = 'none';
  applyBgLayer();
  loadSketches();
});

// ─── Sketch sandbox: эфемерные GeoJSON-overlays из catalog/sketches/ ───
// Подгружает список с /sketches → создаёт чекбокс на каждый файл в блоке
// «🧪 Эксперименты». Toggle добавляет/удаляет MapLibre source + layers.

const SKETCH_PALETTE = ['#f6c14b', '#7eb8ff', '#fe9b6e', '#3aa260', '#a569bd',
                        '#5dade2', '#e74c3c', '#cdb04a', '#9b59b6'];

async function loadSketches() {
  let list = [];
  try {
    const r = await fetch('/sketches');
    if (r.ok) list = await r.json();
  } catch { return; }
  const block = document.getElementById('sketches-block');
  const container = document.getElementById('sketches-list');
  if (!block || !container) return;
  if (!list.length) { block.style.display = 'none'; return; }
  block.style.display = '';
  container.innerHTML = '';
  list.forEach((s, i) => {
    const id = 'sketch-' + s.file.replace(/\.geojson$/, '').replace(/[^\w-]/g, '_');
    const color = SKETCH_PALETTE[i % SKETCH_PALETTE.length];
    const wrap = document.createElement('div');
    wrap.style.margin = '4px 0';
    wrap.innerHTML =
      `<label style="display:block;">` +
      `<input type="checkbox" data-sketch="${s.file}" data-color="${color}" data-sid="${id}">` +
      ` <span style="border-left:3px solid ${color};padding-left:6px;">${s.name}` +
      ` <span class="muted" style="font-size:10px;">(${s.feature_count})</span></span>` +
      (s.description ? `<div class="muted" style="font-size:10px;margin-left:22px;">${s.description}</div>` : '') +
      `</label>` +
      `<div id="${id}-temporal" class="sketch-temporal" style="display:none;margin:4px 0 4px 22px;"></div>`;
    container.appendChild(wrap);
  });
  container.querySelectorAll('input[type=checkbox][data-sketch]').forEach(cb => {
    cb.addEventListener('change', () => toggleSketch(cb.dataset.sketch, cb.dataset.sid, cb.dataset.color, cb.checked));
  });
}

// Преобразование год CE → подпись «1500 CE» / «300 BCE».
function _yearLabel(y) {
  if (y === 0) return '0';
  return y > 0 ? `${y} CE` : `${-y} BCE`;
}

// Активные фичи для текущего year — те, у которых [date_start, date_end] ∋ year.
function _temporalFilter(year) {
  return ['all',
    ['<=', ['coalesce', ['to-number', ['get', 'date_start']], -99999], year],
    ['>=', ['coalesce', ['to-number', ['get', 'date_end']],   99999], year],
  ];
}

async function toggleSketch(file, sid, color, on) {
  const srcId = sid + '-src';
  const temporalEl = document.getElementById(sid + '-temporal');
  if (!on) {
    for (const lid of [sid + '-fill', sid + '-line', sid + '-circle', sid + '-label']) {
      if (map.getLayer(lid)) map.removeLayer(lid);
    }
    if (map.getSource(srcId)) map.removeSource(srcId);
    if (temporalEl) { temporalEl.style.display = 'none'; temporalEl.innerHTML = ''; }
    return;
  }
  let geo;
  try {
    const r = await fetch('/sketches/' + file);
    if (!r.ok) return;
    geo = await r.json();
  } catch { return; }
  map.addSource(srcId, { type: 'geojson', data: geo });

  // Если в фичах есть date_start/date_end — рендерим слайдер эпох под чекбоксом.
  const dates = (geo.features || [])
    .map(f => f.properties || {})
    .filter(p => Number.isFinite(+p.date_start) && Number.isFinite(+p.date_end))
    .map(p => [+p.date_start, +p.date_end]);
  let temporalActive = false;
  let currentYear = null;
  if (dates.length && temporalEl) {
    temporalActive = true;
    const yMin = Math.min(...dates.map(d => d[0]));
    const yMax = Math.max(...dates.map(d => d[1]));
    currentYear = Math.round((yMin + yMax) / 2);
    temporalEl.style.display = '';
    temporalEl.innerHTML =
      `<div style="display:flex;align-items:center;gap:6px;font-size:11px;">` +
      `<input type="range" min="${yMin}" max="${yMax}" step="10" value="${currentYear}" ` +
      `id="${sid}-range" style="flex:1;">` +
      `<span id="${sid}-year" style="min-width:62px;text-align:right;color:#f6c14b;">${_yearLabel(currentYear)}</span>` +
      `</div>` +
      `<div id="${sid}-active" class="muted" style="font-size:10px;margin-top:2px;"></div>`;
  }
  // Базовые геометрические фильтры (не временные).
  const baseFillF   = ['any', ['==', ['geometry-type'], 'Polygon'], ['==', ['geometry-type'], 'MultiPolygon']];
  const baseLineF   = ['!=', ['geometry-type'], 'Point'];
  const basePointF  = ['==', ['geometry-type'], 'Point'];
  // Объединяем геометрический фильтр с временным, если активен.
  const wrap = (geomF) => temporalActive ? ['all', geomF, _temporalFilter(currentYear)] : geomF;

  map.addLayer({
    id: sid + '-fill', type: 'fill', source: srcId,
    filter: wrap(baseFillF),
    paint: {
      'fill-color': ['coalesce', ['get', 'color'], color],
      'fill-opacity': 0.30,
      'fill-outline-color': ['coalesce', ['get', 'color'], color],
    },
  });
  map.addLayer({
    id: sid + '-line', type: 'line', source: srcId,
    filter: wrap(baseLineF),
    paint: {
      'line-color': ['coalesce', ['get', 'color'], color],
      'line-width': 2,
      'line-opacity': 0.9,
    },
  });
  map.addLayer({
    id: sid + '-circle', type: 'circle', source: srcId,
    filter: wrap(basePointF),
    paint: {
      'circle-radius': ['coalesce', ['get', 'radius'], 6],
      'circle-color': ['coalesce', ['get', 'color'], color],
      'circle-stroke-color': '#fff',
      'circle-stroke-width': 1.5,
    },
  });
  const labelLayer = {
    id: sid + '-label', type: 'symbol', source: srcId,
    layout: {
      'text-field': ['coalesce', ['get', 'name'], ''],
      'text-size': 11, 'text-anchor': 'top', 'text-offset': [0, 0.8],
      'text-allow-overlap': false,
    },
    paint: {
      'text-color': '#1a1a1a',
      'text-halo-color': '#fff', 'text-halo-width': 1.5,
    },
  };
  if (temporalActive) labelLayer.filter = _temporalFilter(currentYear);
  map.addLayer(labelLayer);

  // Слайдер эпох — обновление фильтров при перетаскивании.
  if (temporalActive) {
    const range = document.getElementById(sid + '-range');
    const yEl   = document.getElementById(sid + '-year');
    const aEl   = document.getElementById(sid + '-active');
    const updateActive = (y) => {
      const active = (geo.features || []).filter(f => {
        const p = f.properties || {};
        return Number.isFinite(+p.date_start) && Number.isFinite(+p.date_end)
          && +p.date_start <= y && +p.date_end >= y;
      });
      const names = active.map(f => f.properties?.name).filter(Boolean);
      aEl.textContent = names.length ? `Активно: ${names.length} (${names.slice(0,3).join(', ')}${names.length>3?'…':''})` : 'нет активных';
    };
    updateActive(currentYear);
    range.addEventListener('input', () => {
      const y = +range.value;
      yEl.textContent = _yearLabel(y);
      const t = _temporalFilter(y);
      if (map.getLayer(sid + '-fill'))   map.setFilter(sid + '-fill',   ['all', baseFillF,  t]);
      if (map.getLayer(sid + '-line'))   map.setFilter(sid + '-line',   ['all', baseLineF,  t]);
      if (map.getLayer(sid + '-circle')) map.setFilter(sid + '-circle', ['all', basePointF, t]);
      if (map.getLayer(sid + '-label'))  map.setFilter(sid + '-label',  t);
      updateActive(y);
    });
  }

  // Click → попап с properties. Регистрируется один раз на эскиз (повторное
  // включение чекбокса не плодит обработчики).
  registerClickLayer({
    group: sid, layers: [sid + '-circle', sid + '-line', sid + '-fill'], kind: 'эскиз',
    title: p => p.name || file,
    html: (p) => {
      const dateLine = (Number.isFinite(+p.date_start) && Number.isFinite(+p.date_end))
        ? `<div class="muted" style="font-size:11px;">${_yearLabel(+p.date_start)} — ${_yearLabel(+p.date_end)}</div>` : '';
      return `<div class="popup-content">
        <h3>${p.name || file}</h3>
        ${dateLine}
        ${p.description ? `<div>${p.description}</div>` : ''}
        ${p.ai_warning ? `<div class="ai-warning">⚠ ${p.ai_warning}</div>` : ''}
        ${p.source_short ? `<div class="source">${p.source_short}</div>` : ''}
      </div>`;
    },
  });
}

// ─── 12. Линейка: расстояние по дуге большого круга, дни пути, профиль высот ───
// Карта в Меркаторе: прямая на экране ≠ кратчайший путь, поэтому и длина, и сама
// линия считаются по дуге большого круга (сфера R = 6371 км, погрешность ≤ 0,5 %).
// Пока линейка включена, клики по карте ставят точки: DOM-click перехватывается
// в capture-фазе на контейнере карты, поэтому попапы слоёв и климатограф
// (двойной клик) не срабатывают — без правок в их обработчиках.

const EARTH_R_KM = 6371.0088;
// Ориентиры суточного перехода; поле «км/сут» в панели можно править.
// climb — добавлять ли поправку на подъёмы по профилю высот.
const TRAVEL_MODES = [
  { id: 'foot',    label: 'Пешком',                kmPerDay: 25,  climb: true },
  { id: 'cart',    label: 'Повозки на волах',      kmPerDay: 15,  climb: true },
  { id: 'caravan', label: 'Вьючный караван',       kmPerDay: 30,  climb: true },
  { id: 'rider',   label: 'Всадник',               kmPerDay: 50,  climb: true },
  { id: 'courier', label: 'Гонец со сменой коней', kmPerDay: 150, climb: false },
  { id: 'ship',    label: 'Парусное судно',        kmPerDay: 120, climb: false },
];
// Правило Нейсмита: +1 ч на 600 м подъёма при 5 км/ч ≈ +8,3 км ровного пути на 1000 м.
const NAISMITH_KM_PER_M = 5 / 600;
const EMPTY_FC = { type: 'FeatureCollection', features: [] };

const measure = {
  active: false,
  points: [],      // [[lon, lat], ...] — вершины в порядке кликов
  markers: [],     // maplibregl.Marker на каждую вершину (перетаскиваемые)
  modeId: 'foot',
  kmPerDay: 25,
  profile: null,   // { dist: [км], elev: [м|null], coords: [[lon, lat]], vertexKm: [км] }
  profileSeq: 0,   // отбрасывает устаревшие ответы /elevation_profile
  chart: null,
};

function escHtml(s) {
  return String(s ?? '').replace(/[&<>"']/g, c =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
}

const _rad = d => d * Math.PI / 180;
const _deg = r => r * 180 / Math.PI;

function gcDistanceKm([lon1, lat1], [lon2, lat2]) {
  const dLat = _rad(lat2 - lat1), dLon = _rad(lon2 - lon1);
  const h = Math.sin(dLat / 2) ** 2 +
            Math.cos(_rad(lat1)) * Math.cos(_rad(lat2)) * Math.sin(dLon / 2) ** 2;
  return 2 * EARTH_R_KM * Math.asin(Math.min(1, Math.sqrt(h)));
}

// Точка на дуге большого круга между a и b, f ∈ [0, 1].
function gcInterpolate(a, b, f) {
  const d = gcDistanceKm(a, b) / EARTH_R_KM;
  if (Math.sin(d) < 1e-9) return [a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f];
  const [lon1, lat1, lon2, lat2] = [a[0], a[1], b[0], b[1]].map(_rad);
  const A = Math.sin((1 - f) * d) / Math.sin(d);
  const B = Math.sin(f * d) / Math.sin(d);
  const x = A * Math.cos(lat1) * Math.cos(lon1) + B * Math.cos(lat2) * Math.cos(lon2);
  const y = A * Math.cos(lat1) * Math.sin(lon1) + B * Math.cos(lat2) * Math.sin(lon2);
  const z = A * Math.sin(lat1) + B * Math.sin(lat2);
  return [_deg(Math.atan2(y, x)), _deg(Math.atan2(z, Math.hypot(x, y)))];
}

// Соседние долготы отличаются < 180° — линия через антимеридиан не «перечёркивает» карту.
function unwrapLons(coords) {
  const out = [coords[0].slice()];
  for (let i = 1; i < coords.length; i++) {
    let lon = coords[i][0];
    const prev = out[i - 1][0];
    while (lon - prev > 180) lon -= 360;
    while (lon - prev < -180) lon += 360;
    out.push([lon, coords[i][1]]);
  }
  return out;
}

function densifyPath(points) {
  const out = [points[0]];
  for (let i = 1; i < points.length; i++) {
    const n = Math.min(256, Math.max(1, Math.ceil(gcDistanceKm(points[i - 1], points[i]) / 20)));
    for (let k = 1; k <= n; k++) out.push(gcInterpolate(points[i - 1], points[i], k / n));
  }
  return unwrapLons(out);
}

// Отрезки ломаной: from — накопленное расстояние до начала отрезка.
function measureSegments() {
  const segs = [];
  let total = 0;
  for (let i = 1; i < measure.points.length; i++) {
    const km = gcDistanceKm(measure.points[i - 1], measure.points[i]);
    segs.push({ from: total, km });
    total += km;
  }
  return { segs, total };
}

function pointAtKm(s, segs) {
  let i = segs.findIndex(sg => s <= sg.from + sg.km);
  if (i < 0) i = segs.length - 1;
  const sg = segs[i];
  return gcInterpolate(measure.points[i], measure.points[i + 1], sg.km ? (s - sg.from) / sg.km : 0);
}

function fmtKm(km) {
  if (km < 1) return `${Math.round(km * 1000)} м`;
  if (km < 100) return `${km.toFixed(1).replace('.', ',')} км`;
  return `${Math.round(km).toLocaleString('ru-RU')} км`;
}

function fmtDays(d) {
  if (d < 1) return 'меньше дня';
  if (d < 10) return `${d.toFixed(1).replace('.', ',')} дн.`;
  return `${Math.round(d).toLocaleString('ru-RU')} дн.`;
}

function fmtLatLon([lon, lat], digits = 4) {
  return `${Math.abs(lat).toFixed(digits)}° ${lat >= 0 ? 'N' : 'S'}, ` +
         `${Math.abs(lon).toFixed(digits)}° ${lon >= 0 ? 'E' : 'W'}`;
}

function ensureMeasureLayers() {
  if (map.getSource('measure-line')) {
    // Поднимаем над слоями, добавленными позже (эскизы и т. п.).
    for (const lid of ['measure-line-casing', 'measure-line', 'measure-hover']) map.moveLayer(lid);
    return;
  }
  map.addSource('measure-line', { type: 'geojson', data: EMPTY_FC });
  map.addSource('measure-hover', { type: 'geojson', data: EMPTY_FC });
  map.addLayer({
    id: 'measure-line-casing', type: 'line', source: 'measure-line',
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: { 'line-color': '#1a1a1a', 'line-width': 5, 'line-opacity': 0.55 },
  });
  map.addLayer({
    id: 'measure-line', type: 'line', source: 'measure-line',
    layout: { 'line-cap': 'round', 'line-join': 'round' },
    paint: { 'line-color': '#f6c14b', 'line-width': 2.5, 'line-dasharray': [3, 2] },
  });
  map.addLayer({
    id: 'measure-hover', type: 'circle', source: 'measure-hover',
    paint: {
      'circle-radius': 6, 'circle-color': '#f6c14b',
      'circle-stroke-color': '#1a1a1a', 'circle-stroke-width': 2,
    },
  });
}

function setMeasureHover(ll) {
  const src = map.getSource('measure-hover');
  if (!src) return;
  src.setData(ll ? { type: 'FeatureCollection', features: [{
    type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: ll },
  }] } : EMPTY_FC);
}

function makeVertexMarker(ll) {
  const el = document.createElement('div');
  el.className = 'measure-vertex';
  el.innerHTML = '<span class="measure-label"></span>';
  const m = new maplibregl.Marker({ element: el, draggable: true }).setLngLat(ll).addTo(map);
  m.on('drag', () => {
    const i = measure.markers.indexOf(m);
    const p = m.getLngLat().wrap();
    measure.points[i] = [p.lng, p.lat];
    renderMeasure({ profile: false });
  });
  m.on('dragend', () => renderMeasure());
  return m;
}

function addMeasurePoint(ll) {
  measure.points.push(ll);
  measure.markers.push(makeVertexMarker(ll));
  renderMeasure();
}

function removeMeasurePoint(i) {
  measure.markers[i].remove();
  measure.markers.splice(i, 1);
  measure.points.splice(i, 1);
  renderMeasure();
}

function renderMeasure({ profile = true } = {}) {
  ensureMeasureLayers();
  const pts = measure.points;
  map.getSource('measure-line').setData(pts.length >= 2 ? {
    type: 'FeatureCollection', features: [{
      type: 'Feature', properties: {},
      geometry: { type: 'LineString', coordinates: densifyPath(pts) },
    }],
  } : EMPTY_FC);
  // У каждой вершины — накопленное расстояние; у последней — итог (жирным).
  const { segs } = measureSegments();
  measure.markers.forEach((m, i) => {
    const el = m.getElement();
    el.classList.toggle('is-last', i > 0 && i === pts.length - 1);
    el.querySelector('.measure-label').textContent = i ? fmtKm(segs[i - 1].from + segs[i - 1].km) : '';
  });
  if (profile) {
    measure.profile = null;
    scheduleProfile();
  }
  updateMeasurePanel();
}

let _profileTimer = null;
function scheduleProfile() {
  clearTimeout(_profileTimer);
  _profileTimer = setTimeout(fetchProfile, 250);
}

async function fetchProfile() {
  const seq = ++measure.profileSeq;
  const { segs, total } = measureSegments();
  if (!total) {
    drawProfile();
    return;
  }
  // ~1 точка на км (разрешение DEM ~1 км), но не меньше 100 и не больше 1000.
  const n = Math.max(100, Math.min(1000, Math.round(total)));
  const dist = [], coords = [];
  for (let k = 0; k <= n; k++) {
    dist.push(total * k / n);
    coords.push(pointAtKm(total * k / n, segs));
  }
  setProfileStatus('загружаю профиль высот…');
  try {
    const r = await fetch('/elevation_profile', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ points: coords }),
    });
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || `сервер ответил ${r.status}`);
    const data = await r.json();
    if (seq !== measure.profileSeq) return;
    measure.profile = {
      dist, coords, elev: data.elevation_m,
      vertexKm: segs.slice(0, -1).map(sg => sg.from + sg.km),
    };
  } catch (err) {
    if (seq !== measure.profileSeq) return;
    setProfileStatus(`профиль недоступен: ${err.message}`);
    return;
  }
  drawProfile();
  updateMeasurePanel();
}

// Набор/сброс высоты с гистерезисом: перепады меньше порога — шум DEM, не считаем
// (иначе на равнине 1-метровые колебания складываются в километры «подъёма»).
const ASCENT_THRESHOLD_M = 20;

function profileStats(elev) {
  let up = 0, down = 0, min = Infinity, max = -Infinity, ref = null;
  for (const v of elev) {
    if (v == null) { ref = null; continue; }
    if (ref == null) ref = v;
    else if (Math.abs(v - ref) >= ASCENT_THRESHOLD_M) {
      if (v > ref) up += v - ref; else down += ref - v;
      ref = v;
    }
    min = Math.min(min, v);
    max = Math.max(max, v);
  }
  return { up, down, min, max };
}

function setProfileStatus(text) {
  document.getElementById('mp-profile-stats').textContent = text;
}

// Вертикальные пунктиры на графике в местах промежуточных вершин.
const profileVertexLines = {
  id: 'profileVertexLines',
  afterDatasetsDraw(chart) {
    const kms = measure.profile?.vertexKm || [];
    const { ctx, chartArea: a, scales: { x } } = chart;
    ctx.save();
    ctx.strokeStyle = 'rgba(246,193,75,0.55)';
    ctx.setLineDash([3, 3]);
    for (const km of kms) {
      const px = x.getPixelForValue(km);
      ctx.beginPath();
      ctx.moveTo(px, a.top);
      ctx.lineTo(px, a.bottom);
      ctx.stroke();
    }
    ctx.restore();
  },
};

function drawProfile() {
  const wrap = document.getElementById('mp-chart-wrap');
  const pr = measure.profile;
  wrap.style.display = pr ? '' : 'none';
  if (!pr) {
    setProfileStatus('');
    return;
  }
  const data = pr.dist.map((d, i) => ({ x: d, y: pr.elev[i] }));
  const st = profileStats(pr.elev);
  const step = pr.dist[1] - pr.dist[0];
  setProfileStatus(Number.isFinite(st.max)
    ? `↑ ${Math.round(st.up).toLocaleString('ru-RU')} м  ↓ ${Math.round(st.down).toLocaleString('ru-RU')} м · ` +
      `${Math.round(st.min).toLocaleString('ru-RU')}…${Math.round(st.max).toLocaleString('ru-RU')} м · ` +
      `шаг ≈ ${fmtKm(step)} (GMTED2010, море = 0)`
    : 'нет данных о высотах (вне покрытия DEM)');
  if (measure.chart) {
    measure.chart.data.datasets[0].data = data;
    measure.chart.options.scales.x.max = pr.dist[pr.dist.length - 1];
    measure.chart.update('none');
    return;
  }
  const canvas = document.getElementById('mp-profile');
  measure.chart = new Chart(canvas, {
    type: 'line',
    data: { datasets: [{
      data,
      parsing: false,
      borderColor: '#d9b26b',
      backgroundColor: 'rgba(217,178,107,0.22)',
      borderWidth: 1.5,
      pointRadius: 0,
      fill: 'start',
      spanGaps: false,
    }] },
    options: {
      animation: false,
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index', intersect: false },
      scales: {
        x: {
          type: 'linear', min: 0, max: pr.dist[pr.dist.length - 1],
          ticks: { color: '#999', font: { size: 10 }, maxTicksLimit: 8, callback: v => fmtKm(v) },
          grid: { color: '#2e2e2e' },
        },
        y: {
          ticks: { color: '#999', font: { size: 10 }, maxTicksLimit: 5, callback: v => `${v} м` },
          grid: { color: '#2e2e2e' },
        },
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          displayColors: false,
          callbacks: {
            title: items => fmtKm(items[0].parsed.x),
            label: item => item.parsed.y == null ? 'нет данных' : `${Math.round(item.parsed.y)} м`,
          },
        },
      },
      // Наведение на график → точка на карте.
      onHover: (evt, active) => {
        const pr2 = measure.profile;
        setMeasureHover(pr2 && active.length ? pr2.coords[active[0].index] : null);
      },
    },
    plugins: [profileVertexLines],
  });
  canvas.addEventListener('mouseleave', () => setMeasureHover(null));
}

function updateMeasurePanel() {
  const panel = document.getElementById('measure-panel');
  panel.hidden = !measure.active;
  if (!measure.active) return;
  const { segs, total } = measureSegments();
  const n = measure.points.length;
  document.getElementById('mp-total').textContent = n >= 2 ? fmtKm(total) : '';
  document.getElementById('mp-summary').textContent = n === 0
    ? 'Кликните по карте — первая точка маршрута.'
    : n === 1
      ? 'Кликните ещё раз — вторая точка.'
      : `${segs.length} ${segs.length === 1 ? 'отрезок' : segs.length < 5 ? 'отрезка' : 'отрезков'} по дуге большого круга`;
  document.getElementById('mp-travel').style.display = n >= 2 ? '' : 'none';
  if (n < 2) {
    document.getElementById('mp-chart-wrap').style.display = 'none';
    setProfileStatus('');
    return;
  }
  const mode = TRAVEL_MODES.find(m => m.id === measure.modeId);
  let days = `≈ ${fmtDays(total / measure.kmPerDay)}`;
  const st = mode.climb && measure.profile ? profileStats(measure.profile.elev) : null;
  if (st && st.up > 0) {
    days += ` · с подъёмами ≈ ${fmtDays((total + st.up * NAISMITH_KM_PER_M) / measure.kmPerDay)}`;
  }
  document.getElementById('mp-days').textContent = days;
}

function startMeasure(from) {
  if (!measure.active) {
    measure.active = true;
    map.getContainer().classList.add('measuring');
    document.querySelector('.measure-btn')?.classList.add('active');
    map.doubleClickZoom.disable();
  }
  if (from) addMeasurePoint(from);
  else renderMeasure();
}

function clearMeasure() {
  measure.markers.forEach(m => m.remove());
  measure.markers = [];
  measure.points = [];
  setMeasureHover(null);
  renderMeasure();
}

function stopMeasure() {
  clearMeasure();
  measure.active = false;
  measure.profileSeq++;
  map.getContainer().classList.remove('measuring');
  document.querySelector('.measure-btn')?.classList.remove('active');
  map.doubleClickZoom.enable();
  updateMeasurePanel();
}

class MeasureControl {
  onAdd() {
    this._container = document.createElement('div');
    this._container.className = 'maplibregl-ctrl maplibregl-ctrl-group';
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'measure-btn';
    btn.title = 'Линейка: измерить расстояние (правый клик по карте — «измерить отсюда»)';
    btn.innerHTML = '<span class="maplibregl-ctrl-icon" aria-hidden="true"></span>';
    btn.addEventListener('click', () => (measure.active ? stopMeasure() : startMeasure()));
    this._container.appendChild(btn);
    return this._container;
  }
  onRemove() {
    this._container.remove();
  }
}
map.addControl(new MeasureControl(), 'top-right');

// Перехват кликов в режиме линейки (capture-фаза — раньше обработчиков MapLibre).
{
  const mapEl = map.getContainer();
  let downAt = null;
  mapEl.addEventListener('pointerdown', (e) => { downAt = [e.clientX, e.clientY]; }, true);
  mapEl.addEventListener('click', (e) => {
    if (!measure.active || !map.getCanvasContainer().contains(e.target)) return;
    e.stopPropagation();
    // Сдвиг между нажатием и отпусканием — это перетаскивание карты или вершины.
    if (downAt && Math.hypot(e.clientX - downAt[0], e.clientY - downAt[1]) > 3) return;
    const vertexEl = e.target.closest('.measure-vertex');
    if (vertexEl) {
      const i = measure.markers.findIndex(m => m.getElement() === vertexEl);
      if (i >= 0) removeMeasurePoint(i);
      return;
    }
    const rect = mapEl.getBoundingClientRect();
    const p = map.unproject([e.clientX - rect.left, e.clientY - rect.top]).wrap();
    addMeasurePoint([p.lng, p.lat]);
  }, true);
  mapEl.addEventListener('dblclick', (e) => {
    if (measure.active && map.getCanvasContainer().contains(e.target)) e.stopPropagation();
  }, true);
}

{
  const modeSel = document.getElementById('mp-mode');
  const speed = document.getElementById('mp-speed');
  modeSel.innerHTML = TRAVEL_MODES.map(m =>
    `<option value="${m.id}">${m.label} — ${m.kmPerDay} км/сут</option>`).join('');
  modeSel.value = measure.modeId;
  speed.value = measure.kmPerDay;
  modeSel.addEventListener('change', () => {
    measure.modeId = modeSel.value;
    measure.kmPerDay = TRAVEL_MODES.find(m => m.id === modeSel.value).kmPerDay;
    speed.value = measure.kmPerDay;
    updateMeasurePanel();
  });
  speed.addEventListener('input', () => {
    const v = Number(speed.value);
    if (v > 0) {
      measure.kmPerDay = v;
      updateMeasurePanel();
    }
  });
  document.getElementById('mp-clear').addEventListener('click', clearMeasure);
  document.getElementById('mp-close').addEventListener('click', stopMeasure);
}

// Правый клик по карте — как в Google Maps: координаты, линейка, «что здесь сейчас».
const mapMenu = document.getElementById('map-menu');
function hideMapMenu() {
  mapMenu.hidden = true;
}
map.on('contextmenu', (e) => {
  const { lng, lat } = e.lngLat.wrap();
  mapMenu.dataset.ll = JSON.stringify([lng, lat]);
  mapMenu.innerHTML = `
    <div class="mm-item" data-act="copy" title="Скопировать координаты">📍 ${lat.toFixed(5)}, ${lng.toFixed(5)}</div>
    <div class="mm-item" data-act="measure">📏 Измерить расстояние отсюда</div>
    <div class="mm-item" data-act="here">🧭 Что здесь сейчас?</div>`;
  mapMenu.style.left = `${e.originalEvent.clientX}px`;
  mapMenu.style.top = `${e.originalEvent.clientY}px`;
  mapMenu.hidden = false;
});
mapMenu.addEventListener('click', (e) => {
  const act = e.target.closest('[data-act]')?.dataset.act;
  if (!act) return;
  const ll = JSON.parse(mapMenu.dataset.ll);
  hideMapMenu();
  if (act === 'copy') navigator.clipboard?.writeText(`${ll[1].toFixed(5)}, ${ll[0].toFixed(5)}`);
  if (act === 'measure') {
    clearMeasure();
    startMeasure(ll);
  }
  if (act === 'here') showWhatIsHere(ll);
});
map.on('movestart', hideMapMenu);
document.addEventListener('mousedown', (e) => {
  if (!mapMenu.hidden && !mapMenu.contains(e.target)) hideMapMenu();
});

// ─── 13. Поиск места: привязка к современным ориентирам ───
// По мере ввода — локальный индекс Natural Earth (/places: страны, города, горы,
// моря, реки — мгновенно). По Enter — OSM Nominatim через сервер (/geocode:
// провинции, районы, любые населённые пункты). Политика Nominatim запрещает
// автодополнение, поэтому в OSM ходим только по явному действию.

const psBox = document.getElementById('place-search');
const psInput = document.getElementById('ps-input');
const psResults = document.getElementById('ps-results');
const placeCard = document.getElementById('place-card');
const search = {
  query: '',
  local: [],
  osm: null, osmQuery: null, osmLoading: false, osmError: null,
  items: [],       // выбираемые строки выпадашки (для ↑↓ / Enter)
  active: -1,
  pin: null,
};

function kindIcon(kind = '') {
  if (/река|ручей|канал|эстуарий/.test(kind)) return '〰';
  if (/озеро|море|залив|пролив|океан|водохр|водоём|лагуна|фьорд|акватория|риф/.test(kind)) return '🌊';
  if (/горы|хребет|вершина|вулкан|плато|нагорье|перевал|предгорья|ущелье/.test(kind)) return '⛰';
  if (/остров|архипелаг/.test(kind)) return '🏝';
  if (/пустыня/.test(kind)) return '🏜';
  if (/страна|территория/.test(kind)) return '🏳';
  if (/регион|провинция|округ|район|муниципалитет|квартал/.test(kind)) return '▦';
  if (/город|столица|центр региона|село|деревня|хутор|населённый/.test(kind)) return '●';
  return '📍';
}

// Координаты в строке поиска: «55.75, 37.62», «-6.2 106.8», «55°45′N 37°37′E», «55,75 37,62».
function parseCoords(s) {
  const t = s.trim().replace(/(\d),(\d)/g, '$1.$2');
  const comp = String.raw`(-?\d+(?:\.\d+)?)\s*°?\s*(?:(\d+(?:\.\d+)?)\s*['′’]\s*)?` +
               String.raw`(?:(\d+(?:\.\d+)?)\s*(?:"|″|''|′′)\s*)?([NSEWСЮВЗ])?`;
  const m = t.match(new RegExp(`^${comp}\\s*[,;\\s]\\s*${comp}$`, 'i'));
  if (!m) return null;
  const val = (d, mi, se, hemi) => {
    let v = Math.abs(+d) + (+mi || 0) / 60 + (+se || 0) / 3600;
    if (d.startsWith('-') || /[SWЮЗ]/i.test(hemi || '')) v = -v;
    return v;
  };
  let a = val(m[1], m[2], m[3], m[4]);
  let b = val(m[5], m[6], m[7], m[8]);
  // По умолчанию «широта, долгота»; если у первого числа полушарие E/W — наоборот.
  if (/[EWВЗ]/i.test(m[4] || '') || /[NSСЮ]/i.test(m[8] || '')) [a, b] = [b, a];
  if (Math.abs(a) > 90 || Math.abs(b) > 180) return null;
  return [b, a];
}

function placeRowHtml(p) {
  const title = p.name_ru || p.name;
  const alt = p.name_ru && p.name && p.name !== p.name_ru ? p.name : '';
  const ctx = p.source === 'osm' ? p.display_name.split(', ').slice(1).join(', ') : p.context;
  return `<span class="ps-ic">${kindIcon(p.kind_ru)}</span><div>
    <b>${escHtml(title)}</b>${alt ? ` <span class="ps-alt">${escHtml(alt)}</span>` : ''}
    <div class="ps-sub">${escHtml([p.kind_ru, ctx].filter(Boolean).join(' · '))}</div></div>`;
}

function renderSearchResults() {
  const q = search.query;
  const items = [];
  const rows = [];
  const add = (item, html) => {
    rows.push(`<div class="ps-item${items.length === search.active ? ' active' : ''}" data-idx="${items.length}">${html}</div>`);
    items.push(item);
  };
  const coords = parseCoords(q);
  if (coords) {
    add({ type: 'coords', coords },
      `<span class="ps-ic">📍</span><div><b>${fmtLatLon(coords)}</b><div class="ps-sub">перейти к координатам</div></div>`);
  }
  if (search.local.length) {
    rows.push('<div class="ps-group">Карта · Natural Earth</div>');
    search.local.forEach(p => add({ type: 'place', place: p }, placeRowHtml(p)));
  }
  if (!coords && q.length >= 2) {
    rows.push('<div class="ps-group">Весь мир · OpenStreetMap</div>');
    if (search.osmQuery === q && search.osmLoading) {
      rows.push('<div class="ps-note">Ищу в OpenStreetMap…</div>');
    } else if (search.osmQuery === q && search.osmError) {
      rows.push(`<div class="ps-note ps-err">${escHtml(search.osmError)}</div>`);
    } else if (search.osmQuery === q && search.osm) {
      if (!search.osm.length) rows.push('<div class="ps-note">Ничего не найдено</div>');
      search.osm.forEach(p => add({ type: 'place', place: p }, placeRowHtml(p)));
    } else {
      add({ type: 'osm' }, `<span class="ps-ic">🌍</span><div>Искать «${escHtml(q)}» в OpenStreetMap
        <span class="ps-kbd">Enter</span><div class="ps-sub">провинции, районы, любые населённые пункты</div></div>`);
    }
  }
  search.items = items;
  psResults.innerHTML = rows.join('');
  psResults.hidden = !rows.length;
}

function hideSearchResults() {
  psResults.hidden = true;
  search.active = -1;
}

let _psTimer = null;
async function fetchLocalPlaces() {
  const q = search.query;
  let data = [];
  if (q.length >= 2 && !parseCoords(q)) {
    try {
      const r = await fetch(`/places?q=${encodeURIComponent(q)}&limit=6`);
      if (r.ok) data = await r.json();
    } catch {}
  }
  if (q !== search.query) return;
  search.local = data;
  renderSearchResults();
}

async function geocodeOsm(q) {
  const r = await fetch(`/geocode?q=${encodeURIComponent(q)}`);
  if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || `сервер ответил ${r.status}`);
  return r.json();
}

async function searchOsm() {
  const q = search.query;
  if (q.length < 2) return;
  Object.assign(search, { osmQuery: q, osmLoading: true, osmError: null, osm: null, active: -1 });
  renderSearchResults();
  try {
    const data = await geocodeOsm(q);
    if (search.osmQuery === q) search.osm = data;
  } catch (err) {
    if (search.osmQuery === q) search.osmError = `OSM недоступен: ${err.message}`;
  } finally {
    if (search.osmQuery === q) search.osmLoading = false;
  }
  if (q === search.query) {
    renderSearchResults();
    // Курсор на первый результат OSM — следующий Enter сразу его покажет.
    search.active = search.items.findIndex(it => it.place?.source === 'osm');
    renderSearchResults();
  }
}

function chooseSearchItem(it) {
  if (it.type === 'osm') {
    searchOsm();
    return;
  }
  hideSearchResults();
  psInput.blur();
  if (it.type === 'coords') showPoint(it.coords);
  else showPlace(it.place);
}

psInput.addEventListener('input', () => {
  search.query = psInput.value.trim();
  search.active = -1;
  clearTimeout(_psTimer);
  if (!search.query) {
    search.local = [];
    hideSearchResults();
    return;
  }
  renderSearchResults();
  _psTimer = setTimeout(fetchLocalPlaces, 120);
});
psInput.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    if (!search.items.length) return;
    const dir = e.key === 'ArrowDown' ? 1 : -1;
    search.active = (search.active + dir + search.items.length) % search.items.length;
    renderSearchResults();
    e.preventDefault();
  } else if (e.key === 'Enter') {
    e.preventDefault();
    const it = search.items[search.active];
    const coords = parseCoords(search.query);
    if (it) chooseSearchItem(it);
    else if (coords) chooseSearchItem({ type: 'coords', coords });
    else searchOsm();
  } else if (e.key === 'Escape') {
    if (!psResults.hidden) hideSearchResults();
    else psInput.blur();
    e.preventDefault();
  }
});
psInput.addEventListener('focus', () => {
  if (search.query) renderSearchResults();
});
psResults.addEventListener('mousedown', (e) => {
  const row = e.target.closest('.ps-item');
  if (!row) return;
  e.preventDefault();  // не теряем фокус до выбора
  chooseSearchItem(search.items[+row.dataset.idx]);
});
document.getElementById('ps-clear').addEventListener('click', () => {
  psInput.value = '';
  search.query = '';
  search.local = [];
  hideSearchResults();
  clearPlace();
});
document.addEventListener('mousedown', (e) => {
  if (!psBox.contains(e.target)) hideSearchResults();
});

function ensurePlaceLayers() {
  if (map.getSource('place-highlight')) {
    for (const lid of ['place-highlight-fill', 'place-highlight-casing', 'place-highlight-line']) map.moveLayer(lid);
    return;
  }
  map.addSource('place-highlight', { type: 'geojson', data: EMPTY_FC });
  map.addLayer({
    id: 'place-highlight-fill', type: 'fill', source: 'place-highlight',
    paint: { 'fill-color': '#f6c14b', 'fill-opacity': 0.10 },
  });
  map.addLayer({
    id: 'place-highlight-casing', type: 'line', source: 'place-highlight',
    layout: { 'line-join': 'round' },
    paint: { 'line-color': '#1a1a1a', 'line-width': 5, 'line-opacity': 0.5 },
  });
  map.addLayer({
    id: 'place-highlight-line', type: 'line', source: 'place-highlight',
    layout: { 'line-join': 'round' },
    paint: { 'line-color': '#f6c14b', 'line-width': 2.5 },
  });
}

function setPlaceHighlight(geom, pinAt) {
  ensurePlaceLayers();
  map.getSource('place-highlight').setData(geom && geom.type !== 'Point'
    ? { type: 'FeatureCollection', features: [{ type: 'Feature', properties: {}, geometry: geom }] }
    : EMPTY_FC);
  if (search.pin) {
    search.pin.remove();
    search.pin = null;
  }
  if (pinAt) search.pin = new maplibregl.Marker({ color: '#f6c14b' }).setLngLat(pinAt).addTo(map);
}

function clearPlace() {
  placeCard.hidden = true;
  placeCard.dataset.id = '';
  if (map.getSource('place-highlight')) setPlaceHighlight(null, null);
}

function openPlaceCard(id, center, html) {
  placeCard.dataset.id = id;
  placeCard.dataset.center = JSON.stringify(center);
  placeCard.innerHTML = `<span class="pc-close" data-act="close" title="Закрыть">×</span>${html}`;
  placeCard.hidden = false;
}

// Отступы для fitBounds: объект не должен прятаться под левой панелью и карточкой.
function placePadding() {
  const panel = document.querySelector('.panel');
  const left = (panel ? panel.getBoundingClientRect().right : 0) + 40;
  const pad = { top: 200, left, right: 60, bottom: 60 };
  const c = map.getContainer();
  return c.clientWidth - left - pad.right > 200 && c.clientHeight - pad.top - pad.bottom > 150
    ? pad : 40;
}

const PC_MEASURE_BTN = '<button type="button" data-act="measure">📏 Измерить отсюда</button>';

async function showPlace(p) {
  const center = p.center || [p.lon, p.lat];
  const [w, s, e, n] = p.bbox;
  const isPoint = e - w < 1e-6 && n - s < 1e-6;  // города NE: bbox схлопнут в точку
  psInput.value = p.name_ru || p.name;
  search.query = psInput.value;
  setPlaceHighlight(null, null);
  if (isPoint) map.flyTo({ center, zoom: Math.max(map.getZoom(), 8) });
  else map.fitBounds([[w, s], [e, n]], { padding: placePadding(), maxZoom: 12, duration: 1200 });

  const title = p.name_ru || p.name;
  const alt = p.name_ru && p.name && p.name !== p.name_ru ? p.name : '';
  const ctx = p.source === 'osm' ? p.display_name.split(', ').slice(1).join(', ') : p.context;
  const links = [];
  const [lang, ...rest] = (p.wikipedia || '').split(':');
  if (rest.length && /^[a-z-]{2,12}$/.test(lang)) {  // тег OSM вида «id:Sumatera Barat»
    links.push(`<a href="https://${lang}.wikipedia.org/wiki/${encodeURIComponent(rest.join(':').replace(/ /g, '_'))}" target="_blank" rel="noopener">Википедия (${escHtml(lang)})</a>`);
  }
  if (p.wikidata) links.push(`<a href="https://www.wikidata.org/wiki/${encodeURIComponent(p.wikidata)}" target="_blank" rel="noopener">Wikidata</a>`);
  if (p.source === 'osm') {
    const t = { N: 'node', W: 'way', R: 'relation' }[p.osm_type];
    links.push(`<a href="https://www.openstreetmap.org/${t}/${p.osm_id}" target="_blank" rel="noopener">OSM</a>`);
  }
  const popLabel = p.source === 'osm' ? 'Население (OSM)' : 'Население агломерации (NE)';
  openPlaceCard(p.id, center, `
    <h3>${kindIcon(p.kind_ru)} ${escHtml(title)}</h3>
    ${alt ? `<div class="meta">${escHtml(alt)}</div>` : ''}
    <div class="meta">${escHtml([p.kind_ru, ctx].filter(Boolean).join(' · '))}</div>
    ${p.pop ? `<div class="meta">${popLabel}: ${p.pop.toLocaleString('ru-RU')}</div>` : ''}
    <div class="meta">📌 ${fmtLatLon(center)}</div>
    <div class="pc-actions">${PC_MEASURE_BTN}<button type="button" data-act="here">🧭 Что здесь сейчас?</button></div>
    ${links.length ? `<div class="pc-links">${links.join(' · ')}</div>` : ''}
    <div class="pc-src">${p.source === 'osm' ? '© участники OpenStreetMap (Nominatim)' : 'Natural Earth 10m'}</div>`);

  let geom = null;
  try {
    if (p.source === 'ne' && !isPoint) {
      const r = await fetch(`/places/${encodeURIComponent(p.id)}`);
      if (r.ok) geom = (await r.json()).geometry;
    } else if (p.source === 'osm' && p.osm_type !== 'N') {
      // Допуск упрощения контура ~1/500 размера объекта: страна — грубее, город — детальнее.
      const tol = Math.min(0.05, Math.max(0.0005, Math.max(e - w, n - s) / 500));
      const r = await fetch(`/geocode/shape?osm_type=${p.osm_type}&osm_id=${p.osm_id}&tol=${tol.toFixed(4)}`);
      if (r.ok) geom = (await r.json()).geometry;
    }
  } catch {}
  if (placeCard.dataset.id !== p.id) return;  // пока грузили, выбрали другое
  setPlaceHighlight(geom, !geom || geom.type === 'Point' ? center : null);
}

function showPoint(ll) {
  setPlaceHighlight(null, ll);
  map.flyTo({ center: ll, zoom: Math.max(map.getZoom(), 8) });
  openPlaceCard(`pt:${ll}`, ll, `
    <h3>📍 ${fmtLatLon(ll, 5)}</h3>
    <div class="pc-actions">${PC_MEASURE_BTN}<button type="button" data-act="here">🧭 Что здесь сейчас?</button></div>`);
}

// «Что здесь сейчас?» — современная адм. принадлежность точки (OSM Nominatim reverse).
// Каждый уровень иерархии кликабелен: ищет его в OSM и подсвечивает границы.
async function showWhatIsHere(ll) {
  const id = `here:${ll}`;
  setPlaceHighlight(null, ll);
  openPlaceCard(id, ll, `
    <h3>🧭 Что здесь сейчас</h3>
    <div class="meta">📌 ${fmtLatLon(ll)}</div>
    <div class="meta pc-hier">запрашиваю OpenStreetMap…</div>`);
  let html;
  try {
    const r = await fetch(`/geocode/reverse?lat=${ll[1]}&lon=${ll[0]}`);
    if (!r.ok) throw new Error((await r.json().catch(() => ({}))).detail || `сервер ответил ${r.status}`);
    const d = await r.json();
    html = d.hierarchy.length
      ? d.hierarchy.map((h, i) => {
          const q = d.hierarchy.slice(0, i + 1).reverse().map(x => x.name).join(', ');
          return `<span class="pc-chip" data-act="chip" data-q="${escHtml(q)}" title="${escHtml(h.level)} — показать границы">${escHtml(h.name)}</span>`;
        }).join(' <span class="pc-sep">›</span> ')
      : 'вне административных границ (море?)';
  } catch (err) {
    html = `<span class="ps-err">OSM недоступен: ${escHtml(err.message)}</span>`;
  }
  if (placeCard.dataset.id !== id) return;
  placeCard.querySelector('.pc-hier').innerHTML = html;
  placeCard.insertAdjacentHTML('beforeend', `
    <div class="pc-actions">${PC_MEASURE_BTN}</div>
    <div class="pc-src">© участники OpenStreetMap (Nominatim)</div>`);
}

async function geocodeAndShow(q) {
  try {
    const res = await geocodeOsm(q);
    // Предпочитаем границу (relation) точке-центру.
    const best = res.find(p => p.osm_type === 'R') || res[0];
    if (best) showPlace(best);
  } catch {}
}

placeCard.addEventListener('click', (e) => {
  const el = e.target.closest('[data-act]');
  if (!el) return;
  const ll = JSON.parse(placeCard.dataset.center || 'null');
  if (el.dataset.act === 'close') clearPlace();
  if (el.dataset.act === 'measure' && ll) {
    clearMeasure();
    startMeasure(ll);
  }
  if (el.dataset.act === 'here' && ll) showWhatIsHere(ll);
  if (el.dataset.act === 'chip') geocodeAndShow(el.dataset.q);
});
