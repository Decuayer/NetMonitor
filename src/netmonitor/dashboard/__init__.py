"""
Optional Streamlit dashboard.

Importing this package does NOT import streamlit; only `launch()` needs it,
and it runs the dashboard in a separate `python -m streamlit` process.
Install the extra with: pip install 'netmonitor[dashboard]'
"""

import importlib.util
import os
import subprocess
import sys
from typing import List, Optional

APP_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app.py")
REQUIRED_MODULES = ("streamlit", "pandas", "numpy")


def missing_dependencies() -> List[str]:
    """Names of dashboard dependencies that are not importable."""
    return [m for m in REQUIRED_MODULES if importlib.util.find_spec(m) is None]


def build_command(port: Optional[int] = None, address: Optional[str] = None,
                  extra_args: Optional[List[str]] = None) -> List[str]:
    """Command line used to start the Streamlit server."""
    cmd = [sys.executable, "-m", "streamlit", "run", APP_PATH,
           "--browser.gatherUsageStats", "false"]
    if port is not None:
        cmd += ["--server.port", str(port)]
    if address is not None:
        cmd += ["--server.address", address]
    return cmd + list(extra_args or [])


def launch(port: Optional[int] = None, address: Optional[str] = None,
           extra_args: Optional[List[str]] = None) -> int:
    """Run the dashboard in the foreground; returns the exit code."""
    missing = missing_dependencies()
    if missing:
        print("The dashboard needs: " + ", ".join(missing), file=sys.stderr)
        print("Install with: pip install 'netmonitor[dashboard]'", file=sys.stderr)
        return 1
    try:
        return subprocess.call(build_command(port, address, extra_args))
    except KeyboardInterrupt:
        return 0
