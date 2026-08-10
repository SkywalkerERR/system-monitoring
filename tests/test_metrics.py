"""Тесты нормализации диска и безопасного get_disk."""

from __future__ import annotations

from unittest.mock import patch

from system_monitor.metrics import get_disk, normalize_disk_path


def test_normalize_disk_path_drive_letter() -> None:
    assert normalize_disk_path("C") == "C:\\"
    assert normalize_disk_path("d") == "d:\\"
    assert normalize_disk_path("D:") == "D:\\"


def test_normalize_disk_path_keeps_full_path() -> None:
    assert normalize_disk_path("C:\\") == "C:\\"
    assert normalize_disk_path("E:\\Data") == "E:\\Data"


def test_normalize_disk_path_strips_quotes_and_empty() -> None:
    assert normalize_disk_path('"C:"') == "C:\\"
    assert normalize_disk_path("") == "C:\\"
    assert normalize_disk_path("   ") == "C:\\"


def test_get_disk_returns_zeros_on_missing_path() -> None:
    assert get_disk("Z:\\definitely-missing-path-xyz") == (0.0, 0.0, 0.0)


def test_get_disk_converts_bytes_to_gib() -> None:
    class FakeUsage:
        used = 2 * (1024**3)
        total = 8 * (1024**3)
        percent = 25.0

    with patch("system_monitor.metrics.psutil.disk_usage", return_value=FakeUsage()):
        used, total, percent = get_disk("C:\\")

    assert used == 2.0
    assert total == 8.0
    assert percent == 25.0
