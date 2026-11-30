"""
Platform helpers for Network Monitor.

Keeps the macOS/Linux differences (default interface discovery, local
address lookup, lsof parsing, privilege hints) in one place so the rest of
the code can stay platform-neutral. Nothing here imports scapy.
"""

import os
import shutil
import subprocess
import sys
from typing import Iterable, Optional, Set, Tuple

IS_MACOS = sys.platform == "darwin"
IS_LINUX = sys.platform.startswith("linux")

LOOPBACK_INTERFACES = {"lo", "lo0"}


def parse_proc_net_route(text: str) -> Optional[str]:
    """
    Return the interface carrying the IPv4 default route from the contents
    of /proc/net/route, or None if there is no default route.

    When several default routes exist the one with the lowest metric wins.
    """
    best: Optional[Tuple[int, str]] = None
    for line in text.splitlines()[1:]:
        fields = line.split()
        if len(fields) < 8:
            continue
        iface, destination, flags, metric = fields[0], fields[1], fields[3], fields[6]
        try:
            is_up = int(flags, 16) & 0x1
            metric_val = int(metric)
        except ValueError:
            continue
        if destination == "00000000" and is_up:
            if best is None or metric_val < best[0]:
                best = (metric_val, iface)
    return best[1] if best else None


def parse_route_get_default(text: str) -> Optional[str]:
    """Parse the output of macOS `route -n get default` for the interface."""
    for line in text.splitlines():
        key, _, value = line.strip().partition(":")
        if key.strip() == "interface" and value.strip():
            return value.strip()
    return None


def _first_active_interface() -> Optional[str]:
    """Fallback: first non-loopback interface psutil reports as up."""
    try:
        import psutil
        for name, stats in psutil.net_if_stats().items():
            if stats.isup and name not in LOOPBACK_INTERFACES:
                return name
    except Exception:
        pass
    return None


def default_interface() -> Optional[str]:
    """
    Best guess at the interface to capture on.

    Order: NETMONITOR_INTERFACE env var, the default-route interface, the
    first active non-loopback interface. Returns None if nothing is found,
    in which case scapy picks its own default.
    """
    env_iface = os.environ.get("NETMONITOR_INTERFACE")
    if env_iface:
        return env_iface

    iface = None
    if IS_LINUX:
        try:
            with open("/proc/net/route") as fh:
                iface = parse_proc_net_route(fh.read())
        except OSError:
            iface = None
    elif IS_MACOS:
        try:
            result = subprocess.run(
                ["route", "-n", "get", "default"],
                capture_output=True, text=True, timeout=2,
            )
            if result.returncode == 0:
                iface = parse_route_get_default(result.stdout)
        except (OSError, subprocess.SubprocessError):
            iface = None

    return iface or _first_active_interface()


def local_addresses() -> Set[str]:
    """All IP addresses assigned to this host's interfaces."""
    addrs: Set[str] = set()
    try:
        import psutil
        import socket
        for entries in psutil.net_if_addrs().values():
            for entry in entries:
                if entry.family in (socket.AF_INET, socket.AF_INET6):
                    # Strip IPv6 zone index (fe80::1%eth0)
                    addrs.add(entry.address.split("%", 1)[0])
    except Exception:
        pass
    return addrs


def local_side(packet: dict, local_ips: Iterable[str]) -> Tuple[Optional[int], Optional[str], Optional[int]]:
    """
    Work out which end of a packet belongs to this host.

    Returns (local_port, remote_ip, remote_port). If the destination is a
    local address the packet is incoming, otherwise it is treated as
    outgoing (the original behaviour).
    """
    local_ips = set(local_ips)
    if packet.get("dest_ip") in local_ips and packet.get("source_ip") not in local_ips:
        return packet.get("dest_port"), packet.get("source_ip"), packet.get("source_port")
    return packet.get("source_port"), packet.get("dest_ip"), packet.get("dest_port")


def parse_lsof_output(text: str) -> Tuple[Optional[int], Optional[str]]:
    """Parse `lsof -F pcn` output into (pid, command) for the first process."""
    pid = None
    for line in text.splitlines():
        if line.startswith("p"):
            try:
                pid = int(line[1:])
            except ValueError:
                pid = None
        elif line.startswith("c") and pid is not None:
            return pid, line[1:]
    return None, None


def has_lsof() -> bool:
    return shutil.which("lsof") is not None


def is_root() -> bool:
    return hasattr(os, "geteuid") and os.geteuid() == 0


# Linux capability numbers (include/uapi/linux/capability.h)
CAP_NET_ADMIN = 12
CAP_NET_RAW = 13


def parse_cap_eff(status_text: str) -> int:
    """Effective capability mask from the contents of /proc/<pid>/status."""
    for line in status_text.splitlines():
        if line.startswith("CapEff:"):
            try:
                return int(line.split(":", 1)[1].strip(), 16)
            except ValueError:
                return 0
    return 0


def effective_capabilities() -> int:
    """Effective capability mask of this process (0 if unknown/not Linux)."""
    if not IS_LINUX:
        return 0
    try:
        with open("/proc/self/status") as fh:
            return parse_cap_eff(fh.read())
    except OSError:
        return 0


def has_capture_privileges() -> bool:
    """
    True if this process may open raw packet sockets: root, or on Linux a
    non-root process holding CAP_NET_RAW (e.g. the systemd service, which
    grants it through AmbientCapabilities=).
    """
    return is_root() or bool(effective_capabilities() & (1 << CAP_NET_RAW))


def privilege_hint() -> str:
    """Platform-specific explanation of why root is needed."""
    if IS_MACOS:
        return ("Packet capture on macOS needs root to open the BPF devices "
                "(/dev/bpf*).")
    if IS_LINUX:
        return ("Packet capture on Linux needs root or CAP_NET_RAW for raw "
                "sockets. Mapping other users' connections to processes "
                "additionally needs root or both CAP_SYS_PTRACE and "
                "CAP_DAC_READ_SEARCH.")
    return "Packet capture requires administrator privileges."
