"""CLI: аргументы и запуск меню."""

from __future__ import annotations

import argparse

from system_monitor.config import MonitorConfig
from system_monitor.menu import run_menu
from system_monitor.metrics import normalize_disk_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="system-monitor",
        description="Терминальный системный монитор для Windows",
    )
    parser.add_argument(
        "-i",
        "--interval",
        type=float,
        default=2.0,
        help="Интервал обновления по умолчанию в секундах (можно сменить в меню)",
    )
    parser.add_argument(
        "-d",
        "--disk",
        default="C:\\",
        help=r"Диск по умолчанию (например C:\ или D:\), можно сменить в меню",
    )
    parser.add_argument(
        "-n",
        "--top",
        type=int,
        default=10,
        help="Сколько процессов показывать в топе (1–50)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)

    if args.interval <= 0:
        raise SystemExit("Ошибка: --interval должен быть больше 0")
    if args.top < 1 or args.top > 50:
        raise SystemExit("Ошибка: --top должен быть от 1 до 50")

    config = MonitorConfig(
        interval=args.interval,
        disk_path=normalize_disk_path(args.disk),
        top_n=args.top,
    )

    try:
        run_menu(config)
    except KeyboardInterrupt:
        print("\nВыход.")


if __name__ == "__main__":
    main()
