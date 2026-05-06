"""Дискретная ось времени для палеоклимата (CHELSA-TraCE21k).

15 стопов от LGM (~21 kyr BP) до 1990 CE с возрастающей плотностью
к настоящему. Гранулярность подбирается под содержательные климатические
события (LGM → Bølling–Allerød → Younger Dryas → 8.2 ka event → MWP → LIA),
а не под равномерное разбиение, потому что CHELSA усредняет по 100-летним
окнам и суб-миллениальная вариация на её сетке артефактная.

API:
    TIME_AXIS — список (year_ce, chelsa_timestep) кортежей. Отсортирован
                по возрастанию year_ce; year_ce<0 = до н.э.
    nearest_stop(year_ce) — возвращает ближайший (year_ce, timestep) стоп.
    year_ce_to_human(y) — «6000 BCE» / «1500 CE».
    folder_label(year_ce) — строка для именования папок: «-6000» / «1500».

Convention timestep ↔ year (подтверждено через HEAD-проверку S3-бакета
https://os.zhdk.cloud.switch.ch/chelsav1/chelsa_trace/):
    timestep -200 ≈ 21 kyr BP (LGM) — самый ранний доступный.
    timestep   0  ≈ 0 CE.
    timestep  20  ≈ 1990 CE — самый поздний.
"""
from __future__ import annotations


# (год CE,  CHELSA timestep). Отрицательный year_ce = BCE.
# Точное соответствие timestep ↔ год — приближение (~100 лет/шаг,
# но шаг меняется немного нелинейно на краях диапазона). Здесь
# используем округлённые значения для удобной навигации; pipeline
# скачки сверяется с реальным S3 через HEAD-запросы.
TIME_AXIS: list[tuple[int, int]] = [
    # ── Плейстоцен (5 стопов) ──
    (-19000, -200),  # LGM (~21 kyr BP)
    (-16000, -180),
    (-13000, -150),  # Bølling–Allerød
    (-11000, -130),  # Younger Dryas
    (-10000, -120),  # граница голоцена
    # ── Ранний/средний голоцен (4 стопа) ──
    ( -8000, -100),  # 8.2 ka event
    ( -6000,  -80),  # средний климатический оптимум
    ( -4000,  -60),  # неолит, ранние государства
    ( -2000,  -40),  # бронзовый век
    # ── Поздний голоцен / историч. (4 стопа) ──
    (     0,  -20),  # рубеж эр (Римский тёплый период)
    (   500,  -15),  # «тёмные века»
    (  1000,  -10),  # Средневековый тёплый период (MWP)
    (  1500,    5),  # начало Малого ледникового периода (LIA)
    # ── Недавнее (2 стопа) ──
    (  1850,   18),  # конец LIA
    (  1990,   20),  # современный канон (или fallback к WorldClim)
]


def nearest_stop(year_ce: int) -> tuple[int, int]:
    """Возвращает ближайший к заданному году стоп (year_ce, timestep)."""
    return min(TIME_AXIS, key=lambda s: abs(s[0] - year_ce))


def year_ce_to_human(year_ce: int) -> str:
    """`-6000 → «6000 BCE»`, `1500 → «1500 CE»`, `0 → «1 CE»` (без «года 0»)."""
    if year_ce < 0:
        return f"{-year_ce} BCE"
    if year_ce == 0:
        return "1 CE"
    return f"{year_ce} CE"


def folder_label(year_ce: int) -> str:
    """Имя подпапки для `data/processed/chelsa_trace21k/<label>/<var>.tif`.

    Используем строковую запись года CE: `-6000`, `0`, `1500`.
    """
    return str(year_ce)


def parse_folder_label(label: str) -> int:
    """Обратная операция к folder_label."""
    return int(label)


def is_present_day(year_ce: int) -> bool:
    """Самый поздний стоп (1990 CE) — это «современность», и для него
    бэкенд `/climatograph` использует WorldClim вместо CHELSA.
    """
    return year_ce == TIME_AXIS[-1][0]
