"""Интерактивное меню перед запуском монитора."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table
from rich.text import Text

from system_monitor import __version__, metrics, ui
from system_monitor.collector import Mode, SnapshotCollector
from system_monitor.config import MonitorConfig

console = Console()


def _print_main_menu(config: MonitorConfig) -> None:
    table = Table(show_header=False, box=None, padding=(0, 2))
    table.add_column(style="bold cyan", justify="right")
    table.add_column()
    table.add_row("1", "Общая статистика")
    table.add_row("2", "CPU - загрузка и топ процессов")
    table.add_row("3", "RAM - память и топ процессов")
    table.add_row("4", "Диск - использование и топ по I/O")
    table.add_row("5", "Сеть - скорость активного интерфейса")
    table.add_row("6", "Настройки")
    table.add_row("0", "Выход")

    console.print(
        Panel(
            table,
            title=f"[bold]System Monitor[/] v{__version__}",
            subtitle=Text(config.summary(), style="dim"),
            border_style="bright_blue",
        )
    )


def _ask_choice(prompt: str, valid: set[str]) -> str:
    while True:
        choice = Prompt.ask(prompt, default="1").strip()
        if choice in valid:
            return choice
        console.print("[red]Неверный пункт. Попробуй ещё раз.[/]")


def _settings_menu(config: MonitorConfig) -> None:
    while True:
        console.print()
        table = Table(show_header=False, box=None, padding=(0, 2))
        table.add_column(style="bold cyan", justify="right")
        table.add_column()
        table.add_row("1", f"Выбрать диск (сейчас: {config.disk_path})")
        table.add_row("2", f"Интервал обновления (сейчас: {config.interval:g} с)")
        table.add_row("3", f"Число процессов в топе (сейчас: {config.top_n})")
        table.add_row("0", "Назад")
        console.print(Panel(table, title="[bold]Настройки[/]", border_style="white"))

        choice = _ask_choice("Пункт", {"0", "1", "2", "3"})
        if choice == "0":
            return
        if choice == "1":
            _choose_disk(config)
        elif choice == "2":
            _choose_interval(config)
        elif choice == "3":
            _choose_top_n(config)


def _choose_disk(config: MonitorConfig) -> None:
    disks = metrics.list_disk_paths()
    if not disks:
        console.print("[yellow]Диски не найдены, оставляю текущий.[/]")
        return

    console.print()
    for idx, path in enumerate(disks, start=1):
        mark = " [green]<- текущий[/]" if path == config.disk_path else ""
        console.print(f"  [cyan]{idx}[/]. {path}{mark}")
    console.print("  [cyan]0[/]. Отмена")

    raw = Prompt.ask("Номер диска", default="0").strip()
    if raw == "0":
        return
    try:
        index = int(raw)
        config.disk_path = metrics.normalize_disk_path(disks[index - 1])
        console.print(f"[green]Диск: {config.disk_path}[/]")
    except (ValueError, IndexError):
        console.print("[red]Неверный номер диска.[/]")


def _choose_interval(config: MonitorConfig) -> None:
    raw = Prompt.ask(
        "Интервал в секундах",
        default=str(config.interval),
    ).strip().replace(",", ".")
    try:
        value = float(raw)
        if value <= 0:
            raise ValueError
        config.interval = value
        console.print(f"[green]Интервал: {config.interval:g} с[/]")
    except ValueError:
        console.print("[red]Нужно число > 0.[/]")


def _choose_top_n(config: MonitorConfig) -> None:
    raw = Prompt.ask("Сколько процессов показывать в топе", default=str(config.top_n))
    try:
        value = int(raw.strip())
        if value < 1 or value > 50:
            raise ValueError
        config.top_n = value
        console.print(f"[green]Топ процессов: {config.top_n}[/]")
    except ValueError:
        console.print("[red]Нужно целое число от 1 до 50.[/]")


def _run_monitor(collector: SnapshotCollector, mode: Mode) -> None:
    collector.set_mode(mode)
    console.print(
        "\n[dim]Монитор запущен. Ctrl+C — вернуться в меню.[/]\n"
    )
    try:
        ui.run_ui(collector.collect, collector.config.interval)
    except KeyboardInterrupt:
        console.print("\n[dim]Возврат в меню...[/]\n")


def run_menu(config: MonitorConfig) -> None:
    """Главный цикл меню до выбора «Выход»."""
    collector = SnapshotCollector(config)

    while True:
        _print_main_menu(config)
        choice = _ask_choice(
            "Выбери пункт",
            {"0", "1", "2", "3", "4", "5", "6"},
        )

        if choice == "0":
            console.print("[bold]Выход.[/]")
            return
        if choice == "1":
            _run_monitor(collector, "overview")
        elif choice == "2":
            _run_monitor(collector, "cpu")
        elif choice == "3":
            _run_monitor(collector, "ram")
        elif choice == "4":
            _run_monitor(collector, "disk")
        elif choice == "5":
            _run_monitor(collector, "network")
        elif choice == "6":
            _settings_menu(config)
