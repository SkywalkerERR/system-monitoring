"""Тесты CLI: argparse и валидация."""

from __future__ import annotations

import pytest

from system_monitor.cli import main, parse_args


def test_parse_args_defaults() -> None:
    args = parse_args([])
    assert args.interval == 2.0
    assert args.disk == "C:\\"
    assert args.top == 10


def test_parse_args_custom() -> None:
    args = parse_args(["-i", "1.5", "-d", "D:", "-n", "20"])
    assert args.interval == 1.5
    assert args.disk == "D:"
    assert args.top == 20


def test_main_rejects_bad_interval() -> None:
    with pytest.raises(SystemExit, match="interval"):
        main(["--interval", "0"])


def test_main_rejects_bad_top() -> None:
    with pytest.raises(SystemExit, match="top"):
        main(["--top", "0"])

    with pytest.raises(SystemExit, match="top"):
        main(["--top", "99"])
