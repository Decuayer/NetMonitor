"""
Command-line interface: the `netmonitor` entry point.

Heavy dependencies (scapy) are imported only inside the subcommand that
needs them, so `netmonitor --help` and `netmonitor info` stay fast.
"""

import argparse
import os
import sys
from typing import List, Optional

from . import __version__, config, paths, platform_support


def _cmd_run(args: argparse.Namespace) -> int:
    from .monitor import main as run_monitor

    run_monitor(interface=args.interface)
    return 0


def _cmd_dashboard(args: argparse.Namespace) -> int:
    try:
        from . import dashboard
    except ImportError:
        # Distribution packages (e.g. the Debian package) may leave the
        # dashboard out because streamlit is not in their archive.
        print("The dashboard is not included in this installation.", file=sys.stderr)
        print("Install it separately: see 'Dashboard' in the README "
              "(/usr/share/doc/netmonitor/README.Debian on Debian/Ubuntu).",
              file=sys.stderr)
        return 1
    return dashboard.launch(port=args.port, address=args.address)


def _cmd_info(args: argparse.Namespace) -> int:
    iface = args.interface or config.NETWORK_INTERFACE or platform_support.default_interface()
    print(f"netmonitor {__version__}")
    print(f"platform:   {sys.platform}")
    print(f"interface:  {iface or '(scapy default)'}")
    print(f"database:   {paths.default_database_path()}")
    reader = paths.reader_database_path()
    if reader != paths.default_database_path():
        print(f"  (reading: {reader})")
    print(f"root:       {'yes' if platform_support.is_root() else 'no'}")
    print(f"capture:    {'yes' if platform_support.has_capture_privileges() else 'no'}")
    print(f"lsof:       {'yes' if platform_support.has_lsof() else 'no'}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="netmonitor",
        description="Per-application network traffic monitor.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    # Options shared by subcommands
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument(
        "--db", default=argparse.SUPPRESS, metavar="PATH",
        help=f"SQLite database path (default: ${paths.ENV_DB}, {paths.SYSTEM_DATA_DIR} as root, "
             "else $XDG_DATA_HOME/netmonitor)",
    )
    common.add_argument(
        "-i", "--interface", default=argparse.SUPPRESS,
        help="interface to capture on (default: $NETMONITOR_INTERFACE or the default-route interface)",
    )

    sub = parser.add_subparsers(dest="command", metavar="COMMAND")
    p_run = sub.add_parser("run", parents=[common], help="capture traffic (needs root); the default")
    p_run.set_defaults(func=_cmd_run)
    p_dash = sub.add_parser("dashboard", parents=[common],
                            help="start the Streamlit dashboard (optional extra)")
    p_dash.add_argument("--port", type=int, default=config.DASHBOARD_PORT,
                        help=f"port to listen on (default: {config.DASHBOARD_PORT})")
    p_dash.add_argument("--address", default="127.0.0.1",
                        help="address to bind (default: 127.0.0.1)")
    p_dash.set_defaults(func=_cmd_dashboard)
    p_info = sub.add_parser("info", parents=[common], help="show detected interface and paths")
    p_info.set_defaults(func=_cmd_info)

    # Allow `netmonitor -i eth0` with no subcommand
    parser.add_argument("-i", "--interface", help=argparse.SUPPRESS)
    parser.add_argument("--db", help=argparse.SUPPRESS)
    parser.set_defaults(func=_cmd_run)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.db:
        # Via the environment so the dashboard subprocess sees it too
        os.environ[paths.ENV_DB] = args.db
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
