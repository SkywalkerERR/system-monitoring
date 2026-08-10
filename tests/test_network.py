"""Тесты расчёта и форматирования сетевой скорости."""

from __future__ import annotations

from system_monitor.network import calc_speed, format_speed


def test_calc_speed_basic() -> None:
    prev = (1000, 5000)
    curr = (3000, 9000)
    up, down = calc_speed(prev, curr, elapsed=2.0)
    assert up == 1000.0  # (3000-1000)/2
    assert down == 2000.0  # (9000-5000)/2


def test_calc_speed_zero_or_negative_elapsed() -> None:
    assert calc_speed((0, 0), (100, 100), 0.0) == (0.0, 0.0)
    assert calc_speed((0, 0), (100, 100), -1.0) == (0.0, 0.0)


def test_calc_speed_ignores_counter_reset() -> None:
    # счётчик «откатился» — не показываем отрицательную скорость
    up, down = calc_speed((5000, 5000), (1000, 1000), 1.0)
    assert up == 0.0
    assert down == 0.0


def test_format_speed_units() -> None:
    assert "B/s" in format_speed(100)
    assert "KB/s" in format_speed(2048)
    assert "MB/s" in format_speed(2 * 1024 * 1024)
