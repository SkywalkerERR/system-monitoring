"""Топ процессов по CPU / RAM / дисковому I/O."""

from __future__ import annotations

import time
from typing import Any, Literal

import psutil

SortKey = Literal["cpu", "memory", "io"]

# Системный шум: не приложения, которые пользователь обычно «закрывает»
_SKIP_NAMES = {
    "system idle process",
    "idle",
    "registry",
    "memcompression",  # сжатие RAM в Windows, не обычная программа
}


def warmup_cpu_counters() -> None:
    """Прогрев cpu_percent у процессов (первый вызов часто 0)."""
    for proc in psutil.process_iter(["pid"]):
        try:
            proc.cpu_percent(interval=None)
        except (psutil.Error, AttributeError):
            continue


def _io_total(proc: psutil.Process) -> int | None:
    try:
        io = proc.io_counters()
    except (psutil.Error, AttributeError):
        return None
    return int(io.read_bytes + io.write_bytes)


def _safe_info_value(value: Any, default: Any = None) -> Any:
    """psutil иногда кладёт Exception прямо в proc.info."""
    if value is None or isinstance(value, BaseException):
        return default
    return value


def get_top_processes(
    sort_by: SortKey,
    limit: int = 10,
    prev_io: dict[int, tuple[int, float]] | None = None,
) -> tuple[list[dict[str, Any]], dict[int, tuple[int, float]]]:
    """
    Вернуть (список процессов по убыванию метрики, новый кэш I/O).

    Для sort_by='io' считаем скорость байт/с относительно prev_io.
    prev_io: pid -> (bytes_total, timestamp)
    """
    now = time.perf_counter()
    new_io: dict[int, tuple[int, float]] = {}
    rows: list[dict[str, Any]] = []
    need_io = sort_by == "io"

    for proc in psutil.process_iter(["pid", "name", "memory_percent", "memory_info"]):
        try:
            info = proc.info
            pid = int(info["pid"])
            if pid == 0:
                continue

            name = str(_safe_info_value(info.get("name"), "?") or "?")
            if name.lower() in _SKIP_NAMES:
                continue

            mem_percent = float(
                _safe_info_value(info.get("memory_percent"), 0.0) or 0.0
            )
            mem_info = _safe_info_value(info.get("memory_info"))
            rss_mib = (mem_info.rss / (1024**2)) if mem_info else 0.0
            cpu = float(proc.cpu_percent(interval=None))
        except (psutil.Error, TypeError, ValueError, AttributeError):
            continue

        io_bps = 0.0
        if need_io:
            total_io = _io_total(proc)
            if total_io is not None:
                new_io[pid] = (total_io, now)
                if prev_io and pid in prev_io:
                    prev_total, prev_t = prev_io[pid]
                    dt = now - prev_t
                    if dt > 0 and total_io >= prev_total:
                        io_bps = (total_io - prev_total) / dt

        rows.append(
            {
                "pid": pid,
                "name": name,
                "cpu": cpu,
                "memory": mem_percent,
                "rss_mib": rss_mib,
                "io_bps": io_bps,
            }
        )

    key = {"cpu": "cpu", "memory": "memory", "io": "io_bps"}[sort_by]
    rows.sort(key=lambda row: row[key], reverse=True)
    return rows[: max(1, limit)], new_io if need_io else (prev_io or {})
