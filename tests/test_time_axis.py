"""Тесты для pipelines/time_axis.py."""
from pipelines.time_axis import (
    TIME_AXIS,
    folder_label,
    is_present_day,
    nearest_stop,
    parse_folder_label,
    year_ce_to_human,
)


def test_time_axis_size() -> None:
    assert len(TIME_AXIS) == 15


def test_time_axis_sorted() -> None:
    years = [s[0] for s in TIME_AXIS]
    assert years == sorted(years)


def test_time_axis_range() -> None:
    assert TIME_AXIS[0][0] == -19000  # LGM
    assert TIME_AXIS[-1][0] == 1990   # современный


def test_time_axis_timesteps_in_chelsa_range() -> None:
    # CHELSA-TraCE21k диапазон timesteps: -200..20.
    for _year, ts in TIME_AXIS:
        assert -200 <= ts <= 20, f"timestep {ts} out of CHELSA range"


def test_nearest_stop_exact() -> None:
    assert nearest_stop(-6000) == (-6000, -80)
    assert nearest_stop(1000) == (1000, -10)


def test_nearest_stop_between() -> None:
    # 1700 ближе к 1500 (Δ200) чем к 1850 (Δ150) — проверяю округление
    assert nearest_stop(1700) == (1850, 18)  # 1850 ближе на 150 vs 1500 на 200
    assert nearest_stop(1600) == (1500, 5)   # 1500 ближе на 100 vs 1850 на 250


def test_nearest_stop_clamp() -> None:
    # Запрос за пределами оси — берём крайний стоп.
    assert nearest_stop(-25000) == (-19000, -200)
    assert nearest_stop(2050) == (1990, 20)


def test_year_ce_to_human_bce() -> None:
    assert year_ce_to_human(-6000) == "6000 BCE"
    assert year_ce_to_human(-1) == "1 BCE"


def test_year_ce_to_human_ce() -> None:
    assert year_ce_to_human(1500) == "1500 CE"
    assert year_ce_to_human(0) == "1 CE"


def test_folder_label_roundtrip() -> None:
    for year, _ in TIME_AXIS:
        label = folder_label(year)
        assert parse_folder_label(label) == year


def test_folder_label_format() -> None:
    assert folder_label(-6000) == "-6000"
    assert folder_label(1500) == "1500"
    assert folder_label(0) == "0"


def test_is_present_day() -> None:
    assert is_present_day(1990)
    assert not is_present_day(1500)
    assert not is_present_day(-6000)
