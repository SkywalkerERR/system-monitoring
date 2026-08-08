"""Сбор snapshot для разных режимов мониторинга."""

from __future__ import annotations

import time
from typing import Any, Literal

import psutil

from system_monitor import metrics, network, processes, temperature
from system_monitor.config import MonitorConfig

Mode = Literal["overview", "cpu", "ram", "disk", "network"]


class SnapshotCollector:
    """Держит состояние для сети, I/O процессов и режима UI."""

    def __init__(self, config: MonitorConfig) -> None:
        self.config = config
        self.mode: Mode = "overview"
        self._iface = network.pick_active_interface()
        self._prev_bytes = (
            network.sample_bytes(self._iface) if self._iface else (0, 0)
        )
        self._prev_time = time.perf_counter()
        self._prev_io: dict[int, tuple[int, float]] = {}
        psutil.cpu_percent(interval=None)
        processes.warmup_cpu_counters()

    def set_mode(self, mode: Mode) -> None:
        self.mode = mode
        # Сброс baseline: иначе после долгого сидения в меню
        # первая скорость сети/I/O считается за огромный elapsed.
        self._prev_time = time.perf_counter()
        if self._iface:
            self._prev_bytes = network.sample_bytes(self._iface)
        self._prev_io = {}
        if mode in {"cpu", "ram", "disk"}:
            processes.warmup_cpu_counters()

    def collect(self) -> dict[str, Any]:
        now = time.perf_counter()
        elapsed = max(now - self._prev_time, 1e-6)

        # Нельзя звать cpu_percent() и cpu_percent(percpu=True) подряд:
        # второй замер почти всегда ~0. Для CPU-режима берём per-cpu и среднее.
        if self.mode == "cpu":
            per_cpu = metrics.get_per_cpu_percent()
            cpu = sum(per_cpu) / len(per_cpu) if per_cpu else 0.0
        else:
            per_cpu = []
            cpu = metrics.get_cpu_percent()

        ram_used, ram_total, ram_percent = metrics.get_ram()
        disk_used, disk_total, disk_percent = metrics.get_disk(
            metrics.normalize_disk_path(self.config.disk_path)
        )
        logical, physical = metrics.get_cpu_count()

        up_speed = down_speed = 0.0
        if self._iface:
            curr_bytes = network.sample_bytes(self._iface)
            up_speed, down_speed = network.calc_speed(
                self._prev_bytes, curr_bytes, elapsed
            )
            self._prev_bytes = curr_bytes

        self._prev_time = now

        snapshot: dict[str, Any] = {
            "mode": self.mode,
            "hostname": metrics.get_hostname(),
            "uptime": metrics.get_uptime(),
            "cpu": cpu,
            "cpu_logical": logical,
            "cpu_physical": physical,
            "per_cpu": per_cpu,
            "ram_used": ram_used,
            "ram_total": ram_total,
            "ram_percent": ram_percent,
            "disk_path": self.config.disk_path,
            "disk_used": disk_used,
            "disk_total": disk_total,
            "disk_percent": disk_percent,
            "temp": temperature.get_cpu_temperature_c(),
            "iface": self._iface,
            "down": network.format_speed(down_speed),
            "up": network.format_speed(up_speed),
            "interval": self.config.interval,
            "top_n": self.config.top_n,
            "processes": [],
            "process_sort": None,
        }

        if self.mode == "cpu":
            rows, self._prev_io = processes.get_top_processes(
                "cpu", self.config.top_n, self._prev_io
            )
            snapshot["processes"] = rows
            snapshot["process_sort"] = "cpu"
        elif self.mode == "ram":
            rows, self._prev_io = processes.get_top_processes(
                "memory", self.config.top_n, self._prev_io
            )
            snapshot["processes"] = rows
            snapshot["process_sort"] = "memory"
        elif self.mode == "disk":
            rows, self._prev_io = processes.get_top_processes(
                "io", self.config.top_n, self._prev_io
            )
            snapshot["processes"] = rows
            snapshot["process_sort"] = "io"

        return snapshot
