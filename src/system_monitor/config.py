"""Настройки монитора, общие для меню и UI."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class MonitorConfig:
    """Параметры, которые можно менять из меню."""

    interval: float = 2.0
    disk_path: str = "C:\\"
    top_n: int = 10

    def summary(self) -> str:
        return (
            f"диск={self.disk_path}  "
            f"интервал={self.interval:g} с  "
            f"топ процессов={self.top_n}"
        )
