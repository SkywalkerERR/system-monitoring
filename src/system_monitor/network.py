"""Активный сетевой интерфейс и скорость передачи."""

from __future__ import annotations

import socket

import psutil


_VIRTUAL_MARKERS = (
    "vethernet",
    "hyper-v",
    "vmware",
    "virtualbox",
    "vbox",
    "docker",
    "wsl",
    "tap-windows",
    "bluetooth",
    "vpn",
    "tailscale",
    "radmin",
    "amnezia",
    "zerotier",
    "hamachi",
    "wireguard",
)


def _is_virtual_iface(name: str) -> bool:
    lowered = name.lower()
    return any(marker in lowered for marker in _VIRTUAL_MARKERS)


def _preferred_name_score(name: str) -> int:
    """Ethernet / Wi‑Fi обычно и есть «активный» канал в быту."""
    lowered = name.lower()
    if any(token in lowered for token in ("wi-fi", "wifi", "wlan")):
        return 2
    if "ethernet" in lowered:
        return 2
    return 0


def _best_ipv4(name: str, addrs: dict) -> str | None:
    """Вернуть лучший IPv4: не loopback и не link-local (169.254.x)."""
    best: str | None = None
    for addr in addrs.get(name, []):
        if addr.family != socket.AF_INET:
            continue
        ip = addr.address
        if ip.startswith("127."):
            continue
        if ip.startswith("169.254."):
            # APIPA — интерфейс «как будто есть», но без нормальной сети
            if best is None:
                best = ip
            continue
        return ip
    return best


def pick_active_interface() -> str | None:
    """
    Выбрать «основной» активный интерфейс.

    Приоритет:
    1) не виртуальный (WSL/VPN/Hyper-V/…);
    2) есть обычный IPv4 (не 169.254.x);
    3) имя похоже на Ethernet/Wi‑Fi;
    4) выше nominal speed.
    """
    stats = psutil.net_if_stats()
    addrs = psutil.net_if_addrs()
    # (physical, routable, name_score, speed, name)
    candidates: list[tuple[bool, bool, int, int, str]] = []

    for name, st in stats.items():
        if not st.isup:
            continue

        lowered = name.lower()
        if lowered.startswith("loopback") or name == "lo":
            continue

        ip = _best_ipv4(name, addrs)
        if ip is None:
            continue

        is_physical = not _is_virtual_iface(name)
        is_routable = not ip.startswith("169.254.")
        candidates.append(
            (
                is_physical,
                is_routable,
                _preferred_name_score(name),
                st.speed or 0,
                name,
            )
        )

    if not candidates:
        return None

    candidates.sort(
        key=lambda item: (item[0], item[1], item[2], item[3]),
        reverse=True,
    )
    return candidates[0][4]


def sample_bytes(iface: str) -> tuple[int, int]:
    """Снимок счётчиков: (отправлено байт, получено байт)."""
    counters = psutil.net_io_counters(pernic=True)
    if iface not in counters:
        return 0, 0
    data = counters[iface]
    return int(data.bytes_sent), int(data.bytes_recv)


def calc_speed(
    prev: tuple[int, int],
    curr: tuple[int, int],
    elapsed: float,
) -> tuple[float, float]:
    """
    Скорость в байтах/сек: (upload, download).

    Скорость = дельта байт / дельта времени.
    """
    if elapsed <= 0:
        return 0.0, 0.0

    up = max(0, curr[0] - prev[0]) / elapsed
    down = max(0, curr[1] - prev[1]) / elapsed
    return up, down


def format_speed(bytes_per_sec: float) -> str:
    """Красивый вывод скорости для UI."""
    if bytes_per_sec < 1024:
        return f"{bytes_per_sec:5.1f} B/s"
    if bytes_per_sec < 1024**2:
        return f"{bytes_per_sec / 1024:5.1f} KB/s"
    return f"{bytes_per_sec / (1024**2):5.2f} MB/s"
