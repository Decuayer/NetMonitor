"""
Command-line interface: the `netmonitor` entry point.

Heavy dependencies (scapy) are imported only inside the subcommand that
needs them, so `netmonitor --help` and `netmonitor info` stay fast.
"""

import argparse
import csv
import os
import sys
from datetime import datetime
from typing import List, Optional

from . import __version__, config, paths, platform_support

EXPORT_COLUMNS = [
    "timestamp", "app_name", "pid", "source_ip", "source_port", "dest_ip", "dest_port",
    "dest_hostname", "category", "protocol", "packet_size",
]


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


def _cmd_export(args: argparse.Namespace) -> int:
    from .database import NetworkDatabase

    db_path = paths.reader_database_path()
    if not os.path.exists(db_path):
        print(f"No database at {db_path}: run 'netmonitor run' first or pass --db.", file=sys.stderr)
        return 1
    if args.since > args.until:
        print("--since is later than --until.", file=sys.stderr)
        return 2

    rows = NetworkDatabase(db_path, reader=True).get_connections_by_timerange(args.since, args.until)
    try:
        with open(args.output, "w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=EXPORT_COLUMNS, extrasaction="ignore")
            writer.writeheader()
            for row in reversed(rows):  # oldest first
                row["timestamp"] = datetime.fromtimestamp(row["timestamp"]).astimezone().isoformat()
                writer.writerow(row)
    except OSError as error:
        print(f"Cannot write {args.output}: {error.strerror}", file=sys.stderr)
        return 1
    print(f"Exported {len(rows)} connections to {args.output}")
    return 0


def _timestamp(text: str) -> float:
    try:
        return datetime.fromisoformat(text).timestamp()
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"invalid date or time {text!r}: use YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS") from None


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
    p_export = sub.add_parser("export", parents=[common], help="write the captured traffic to a CSV file")
    p_export.add_argument("-o", "--output", required=True, metavar="FILE", help="CSV file to write")
    p_export.add_argument("--since", type=_timestamp, default=float("-inf"), metavar="TIME",
                          help="first moment to export, e.g. 2026-12-01 or 2026-12-01T08:00:00 (local time)")
    p_export.add_argument("--until", type=_timestamp, default=float("inf"), metavar="TIME",
                          help="last moment to export; a date alone means its first moment")
    p_export.set_defaults(func=_cmd_export)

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
