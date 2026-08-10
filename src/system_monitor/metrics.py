"""Базовые метрики системы: имя ПК, CPU, RAM, диск, аптайм."""

from __future__ import annotations

import platform
import time

import psutil


def get_hostname() -> str:
    """Имя компьютера (как в свойствах системы Windows)."""
    return platform.node() or "unknown"


def get_cpu_percent() -> float:
    """
    Загрузка CPU в %.

    interval=None — неблокирующий режим: процент считается
    относительно предыдущего вызова. Поэтому перед циклом
    монитора нужен «прогревочный» вызов.
    """
    return float(psutil.cpu_percent(interval=None))


def get_per_cpu_percent() -> list[float]:
    """Загрузка каждого логического ядра в %."""
    return [float(x) for x in psutil.cpu_percent(interval=None, percpu=True)]


def get_ram() -> tuple[float, float, float]:
    """Вернуть (использовано ГиБ, всего ГиБ, процент)."""
    mem = psutil.virtual_memory()
    used_gib = mem.used / (1024**3)
    total_gib = mem.total / (1024**3)
    return used_gib, total_gib, float(mem.percent)


def normalize_disk_path(path: str) -> str:
    """Привести путь диска к виду вроде C:\\."""
    cleaned = (path or "").strip().strip('"').strip("'")
    if not cleaned:
        return "C:\\"
    if len(cleaned) == 1 and cleaned.isalpha():
        cleaned = f"{cleaned}:\\"
    elif len(cleaned) == 2 and cleaned[1] == ":" and cleaned[0].isalpha():
        cleaned = cleaned + "\\"
    return cleaned


def get_disk(path: str = "C:\\") -> tuple[float, float, float]:
    """
    Вернуть (использовано ГиБ, всего ГиБ, процент) для диска.

    При ошибке доступа/отсутствии диска — (0, 0, 0), без исключения.
    """
    path = normalize_disk_path(path)
    try:
        usage = psutil.disk_usage(path)
    except (OSError, PermissionError):
        return 0.0, 0.0, 0.0
    used_gib = usage.used / (1024**3)
    total_gib = usage.total / (1024**3)
    return used_gib, total_gib, float(usage.percent)


def list_disk_paths() -> list[str]:
    """Доступные точки монтирования (диски), которые реально читаются."""
    paths: list[str] = []
    for part in psutil.disk_partitions(all=False):
        opts = (part.opts or "").lower()
        if "cdrom" in opts:
            continue
        try:
            psutil.disk_usage(part.mountpoint)
        except (OSError, PermissionError):
            continue
        paths.append(part.mountpoint)
    # стабильный порядок: C:\ раньше остальных
    return sorted(set(paths), key=lambda p: (p.upper() != "C:\\", p.upper()))


def get_uptime() -> str:
    """Человекочитаемый аптайм с момента загрузки ОС."""
    seconds = int(time.time() - psutil.boot_time())
    days, rem = divmod(seconds, 86_400)
    hours, rem = divmod(rem, 3_600)
    minutes, secs = divmod(rem, 60)
    if days:
        return f"{days}д {hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def get_cpu_count() -> tuple[int, int]:
    """(логические ядра, физические ядра или 0 если неизвестно)."""
    logical = psutil.cpu_count(logical=True) or 0
    physical = psutil.cpu_count(logical=False) or 0
    return logical, physical
