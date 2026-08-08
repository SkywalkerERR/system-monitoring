"""Терминальный UI на rich: live-обновление, полоски, топ процессов."""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from rich import box
from rich.console import Group
from rich.live import Live
from rich.panel import Panel
from rich.progress import BarColumn, Progress, TextColumn
from rich.table import Table
from rich.text import Text

from system_monitor import __version__
from system_monitor.network import format_speed


def _bar_style(percent: float) -> str:
    if percent >= 90:
        return "red"
    if percent >= 70:
        return "yellow"
    return "green"


def _make_bar(label: str, percent: float, detail: str = "") -> Progress:
    color = _bar_style(percent)
    progress = Progress(
        TextColumn(f"[bold]{label:<6}[/]"),
        BarColumn(bar_width=28, complete_style=color, finished_style=color),
        TextColumn(f"[cyan]{percent:5.1f}%[/]"),
        TextColumn(detail),
        expand=False,
    )
    task_id = progress.add_task(label, total=100)
    progress.update(task_id, completed=max(0.0, min(percent, 100.0)))
    return progress


def _header(snapshot: dict[str, Any], title_right: str = "") -> Table:
    """
    Важно: Text("...[bold]x[/]") НЕ парсит разметку — теги видны как текст.
    Либо Text.from_markup(...), либо собираем стиль через style=.
    """
    header = Table.grid(expand=True)
    header.add_column(justify="left")
    header.add_column(justify="right")
    header.add_row(
        Text.assemble("ПК: ", (str(snapshot["hostname"]), "bold")),
        Text(title_right or f"v{__version__}", style="dim"),
    )
    header.add_row(
        Text.assemble("Аптайм: ", (str(snapshot["uptime"]), "bold")),
        Text(
            f"ядра: {snapshot['cpu_logical']}/{snapshot['cpu_physical']}",
            style="dim",
        ),
    )
    return header


def _footer(snapshot: dict[str, Any]) -> Text:
    return (
        Text("Обновление каждые ", style="dim")
        + Text(f"{snapshot['interval']:g} с", style="dim cyan")
        + Text("  |  Ctrl+C - назад в меню", style="dim")
    )


def _processes_table(snapshot: dict[str, Any]) -> Table | Text:
    rows = snapshot.get("processes") or []
    sort_by = snapshot.get("process_sort")
    if not rows:
        return Text("Нет данных о процессах", style="dim")

    table = Table(
        title=f"Топ-{snapshot['top_n']} процессов",
        box=box.SIMPLE,
        show_lines=False,
        pad_edge=False,
    )
    table.add_column("#", justify="right", style="dim", width=3)
    table.add_column("PID", justify="right", style="cyan", width=7)
    table.add_column("Имя", overflow="ellipsis", max_width=28)
    table.add_column("CPU %", justify="right")
    table.add_column("RAM %", justify="right")
    table.add_column("RSS", justify="right")
    if sort_by == "io":
        table.add_column("Disk I/O", justify="right")

    for idx, proc in enumerate(rows, start=1):
        values = [
            str(idx),
            str(proc["pid"]),
            str(proc["name"]),
            f"{proc['cpu']:.1f}",
            f"{proc['memory']:.1f}",
            f"{proc['rss_mib']:.0f} MiB",
        ]
        if sort_by == "io":
            values.append(format_speed(proc["io_bps"]))
        table.add_row(*values)
    return table


def build_overview(snapshot: dict[str, Any]) -> Panel:
    temp = snapshot["temp"]
    temp_text = f"{temp:.1f} C" if temp is not None else "N/A"
    temp_style = "green" if temp is not None else "dim"

    info = Table(show_header=False, box=None, padding=(0, 1))
    info.add_column(style="bold")
    info.add_column()
    info.add_row("Температура", Text(temp_text, style=temp_style))
    info.add_row("Диск", snapshot["disk_path"])
    info.add_row("Интерфейс", snapshot["iface"] or "N/A")
    # Стрелки Unicode на Windows cp1251 часто роняют вывод
    info.add_row("Download", Text(snapshot["down"], style="cyan"))
    info.add_row("Upload", Text(snapshot["up"], style="magenta"))

    body = Group(
        _header(snapshot, "общая статистика"),
        Text(""),
        _make_bar("CPU", snapshot["cpu"]),
        _make_bar(
            "RAM",
            snapshot["ram_percent"],
            f"{snapshot['ram_used']:.1f}/{snapshot['ram_total']:.1f} GiB",
        ),
        _make_bar(
            "DISK",
            snapshot["disk_percent"],
            f"{snapshot['disk_used']:.1f}/{snapshot['disk_total']:.1f} GiB",
        ),
        Text(""),
        info,
        Text(""),
        _footer(snapshot),
    )
    return Panel(
        body,
        title="[bold]System Monitor[/]",
        subtitle="[dim]Windows[/]",
        border_style="bright_blue",
        box=box.ROUNDED,
        padding=(1, 2),
    )


def build_cpu_view(snapshot: dict[str, Any]) -> Panel:
    per_cpu = snapshot.get("per_cpu") or []
    core_bars = Group(
        *[_make_bar(f"CPU{i}", pct) for i, pct in enumerate(per_cpu[:16])]
    )
    body = Group(
        _header(snapshot, "CPU"),
        Text(""),
        _make_bar("CPU", snapshot["cpu"], "суммарно"),
        Text(""),
        core_bars if per_cpu else Text(""),
        Text(""),
        _processes_table(snapshot),
        Text(""),
        _footer(snapshot),
    )
    return Panel(
        body,
        title="[bold]CPU Monitor[/]",
        border_style="yellow",
        box=box.ROUNDED,
        padding=(1, 2),
    )


def build_ram_view(snapshot: dict[str, Any]) -> Panel:
    body = Group(
        _header(snapshot, "RAM"),
        Text(""),
        _make_bar(
            "RAM",
            snapshot["ram_percent"],
            f"{snapshot['ram_used']:.1f}/{snapshot['ram_total']:.1f} GiB",
        ),
        Text(""),
        _processes_table(snapshot),
        Text(""),
        _footer(snapshot),
    )
    return Panel(
        body,
        title="[bold]RAM Monitor[/]",
        border_style="magenta",
        box=box.ROUNDED,
        padding=(1, 2),
    )


def build_disk_view(snapshot: dict[str, Any]) -> Panel:
    body = Group(
        _header(snapshot, f"диск {snapshot['disk_path']}"),
        Text(""),
        _make_bar(
            "DISK",
            snapshot["disk_percent"],
            f"{snapshot['disk_used']:.1f}/{snapshot['disk_total']:.1f} GiB",
        ),
        Text(""),
        Text("Топ процессов по скорости дискового I/O", style="dim"),
        _processes_table(snapshot),
        Text(""),
        _footer(snapshot),
    )
    return Panel(
        body,
        title="[bold]Disk Monitor[/]",
        border_style="green",
        box=box.ROUNDED,
        padding=(1, 2),
    )


def build_network_view(snapshot: dict[str, Any]) -> Panel:
    info = Table(show_header=False, box=None, padding=(0, 1))
    info.add_column(style="bold")
    info.add_column()
    info.add_row("Интерфейс", snapshot["iface"] or "N/A")
    info.add_row("Download", Text(snapshot["down"], style="cyan"))
    info.add_row("Upload", Text(snapshot["up"], style="magenta"))
    info.add_row(
        "",
        Text(
            "Топ процессов по сети на Windows без спец. прав недоступен",
            style="dim",
        ),
    )

    body = Group(
        _header(snapshot, "сеть"),
        Text(""),
        info,
        Text(""),
        _footer(snapshot),
    )
    return Panel(
        body,
        title="[bold]Network Monitor[/]",
        border_style="cyan",
        box=box.ROUNDED,
        padding=(1, 2),
    )


def build_view(snapshot: dict[str, Any]) -> Panel:
    mode = snapshot.get("mode", "overview")
    builders = {
        "overview": build_overview,
        "cpu": build_cpu_view,
        "ram": build_ram_view,
        "disk": build_disk_view,
        "network": build_network_view,
    }
    return builders.get(mode, build_overview)(snapshot)


def run_ui(get_snapshot: Callable[[], dict[str, Any]], interval: float) -> None:
    """
    Live-цикл. Ctrl+C выходит из функции (меню ловит и возвращает назад).
    """
    with Live(
        build_view(get_snapshot()),
        refresh_per_second=max(4, int(1 / max(interval, 0.2)) + 2),
        screen=True,
    ) as live:
        while True:
            time.sleep(interval)
            live.update(build_view(get_snapshot()))
