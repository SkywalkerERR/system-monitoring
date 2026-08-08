"""Чтение температуры CPU — best effort, без падений."""

from __future__ import annotations

import time

import psutil

# WMI/датчики не дёргаем каждый тик — кэш на несколько секунд
_CACHE_TTL_SEC = 5.0
_cached_temp: float | None = None
_cached_at: float = 0.0


def get_cpu_temperature_c() -> float | None:
    """
    Вернуть температуру в °C или None.

    Порядок попыток:
    1) psutil.sensors_temperatures() — на Windows обычно пусто;
    2) WMI MSAcpi_ThermalZoneTemperature — тоже часто недоступно.

    Любая ошибка → None (в UI будет N/A).
    """
    global _cached_temp, _cached_at

    now = time.perf_counter()
    if now - _cached_at < _CACHE_TTL_SEC:
        return _cached_temp

    temp = _from_psutil()
    if temp is None:
        temp = _from_wmi()

    _cached_temp = temp
    _cached_at = now
    return temp


def _from_psutil() -> float | None:
    try:
        sensors = psutil.sensors_temperatures() or {}
    except Exception:
        return None

    preferred = ("coretemp", "k10temp", "cpu", "acpitz", "cpu_thermal")
    ordered_keys = [k for k in preferred if k in sensors]
    ordered_keys += [k for k in sensors if k not in ordered_keys]

    readings: list[float] = []
    for key in ordered_keys:
        for entry in sensors[key]:
            current = getattr(entry, "current", None)
            if current is None:
                continue
            try:
                value = float(current)
            except (TypeError, ValueError):
                continue
            if -50.0 <= value <= 150.0:
                readings.append(value)

    if not readings:
        return None
    return max(readings)


def _from_wmi() -> float | None:
    try:
        import wmi  # type: ignore

        client = wmi.WMI(namespace="root\\wmi")
        zones = client.MSAcpi_ThermalZoneTemperature()
    except Exception:
        return None

    values: list[float] = []
    for item in zones:
        try:
            celsius = float(item.CurrentTemperature) / 10.0 - 273.15
        except Exception:
            continue
        if -50.0 <= celsius <= 150.0:
            values.append(celsius)

    if not values:
        return None
    return max(values)
