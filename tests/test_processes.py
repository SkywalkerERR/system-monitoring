"""Тесты фильтра системных процессов и топа."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from system_monitor import processes
from system_monitor.processes import _SKIP_NAMES, get_top_processes


def test_skip_names_contains_windows_noise() -> None:
    assert "system idle process" in _SKIP_NAMES
    assert "memcompression" in _SKIP_NAMES
    assert "registry" in _SKIP_NAMES


def test_get_top_processes_skips_idle_and_sorts_by_memory() -> None:
    idle = MagicMock()
    idle.info = {
        "pid": 0,
        "name": "System Idle Process",
        "memory_percent": 99.0,
        "memory_info": SimpleNamespace(rss=10 * 1024**2),
    }
    idle.cpu_percent.return_value = 0.0

    chrome = MagicMock()
    chrome.info = {
        "pid": 100,
        "name": "chrome.exe",
        "memory_percent": 12.0,
        "memory_info": SimpleNamespace(rss=200 * 1024**2),
    }
    chrome.cpu_percent.return_value = 5.0

    memcomp = MagicMock()
    memcomp.info = {
        "pid": 2876,
        "name": "MemCompression",
        "memory_percent": 20.0,
        "memory_info": SimpleNamespace(rss=500 * 1024**2),
    }
    memcomp.cpu_percent.return_value = 0.0

    notepad = MagicMock()
    notepad.info = {
        "pid": 200,
        "name": "notepad.exe",
        "memory_percent": 3.0,
        "memory_info": SimpleNamespace(rss=20 * 1024**2),
    }
    notepad.cpu_percent.return_value = 1.0

    with patch.object(
        processes.psutil,
        "process_iter",
        return_value=[idle, chrome, memcomp, notepad],
    ):
        rows, _ = get_top_processes("memory", limit=10)

    names = [row["name"] for row in rows]
    assert "System Idle Process" not in names
    assert "MemCompression" not in names
    assert names[0] == "chrome.exe"
    assert names[1] == "notepad.exe"
