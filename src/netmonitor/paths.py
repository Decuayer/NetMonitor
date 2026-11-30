"""
Filesystem locations for Network Monitor.

Database location, in order of precedence:
  1. $NETMONITOR_DB (or `netmonitor --db PATH`, which sets it)
  2. running as root: /var/lib/netmonitor/network_monitor.db
  3. otherwise:       $XDG_DATA_HOME/netmonitor/network_monitor.db
                      ($XDG_DATA_HOME defaults to ~/.local/share)

A non-root reader (e.g. the dashboard) whose own database does not exist
yet falls back to the system database, so `sudo netmonitor run` and a
plain `netmonitor dashboard` see the same data.
"""

import os
from typing import Mapping, Optional

DB_FILENAME = "network_monitor.db"
SYSTEM_DATA_DIR = "/var/lib/netmonitor"
ENV_DB = "NETMONITOR_DB"


def _euid() -> int:
    return os.geteuid() if hasattr(os, "geteuid") else -1


def user_data_dir(environ: Optional[Mapping[str, str]] = None,
                  home: Optional[str] = None) -> str:
    """Per-user data directory following the XDG Base Directory spec."""
    environ = os.environ if environ is None else environ
    xdg = environ.get("XDG_DATA_HOME", "")
    # The spec says relative paths must be ignored
    if xdg and os.path.isabs(xdg):
        base = xdg
    else:
        base = os.path.join(home or os.path.expanduser("~"), ".local", "share")
    return os.path.join(base, "netmonitor")


def default_database_path(euid: Optional[int] = None,
                          environ: Optional[Mapping[str, str]] = None,
                          home: Optional[str] = None) -> str:
    """Where the database is written, ignoring whether it exists."""
    environ = os.environ if environ is None else environ
    override = environ.get(ENV_DB)
    if override:
        return os.path.abspath(os.path.expanduser(override))
    euid = _euid() if euid is None else euid
    if euid == 0:
        return os.path.join(SYSTEM_DATA_DIR, DB_FILENAME)
    return os.path.join(user_data_dir(environ, home), DB_FILENAME)


def reader_database_path(euid: Optional[int] = None,
                         environ: Optional[Mapping[str, str]] = None,
                         home: Optional[str] = None,
                         exists=os.path.exists) -> str:
    """Database to read from: own database, else the system one if present."""
    environ = os.environ if environ is None else environ
    path = default_database_path(euid, environ, home)
    if environ.get(ENV_DB) or exists(path):
        return path
    system_db = os.path.join(SYSTEM_DATA_DIR, DB_FILENAME)
    return system_db if exists(system_db) else path


def ensure_parent_dir(path: str) -> None:
    """Create the database directory if needed (0700 for per-user data)."""
    parent = os.path.dirname(path)
    if parent and not os.path.isdir(parent):
        os.makedirs(parent, mode=0o755 if parent == SYSTEM_DATA_DIR else 0o700,
                    exist_ok=True)
