import csv
import subprocess
import sys
from datetime import datetime

import pytest

from netmonitor import cli, paths
from netmonitor.database import NetworkDatabase


def _dashboard():
    # The Debian package ships without the dashboard subpackage
    return pytest.importorskip("netmonitor.dashboard")


def test_info_reports_interface_and_db(tmp_path, monkeypatch, capsys):
    monkeypatch.delenv(paths.ENV_DB, raising=False)
    db = str(tmp_path / "x.db")
    assert cli.main(["info", "-i", "eth7", "--db", db]) == 0
    out = capsys.readouterr().out
    assert "interface:  eth7" in out
    assert f"database:   {db}" in out


def test_default_command_is_run():
    args = cli.build_parser().parse_args(["-i", "eth0"])
    assert args.func is cli._cmd_run
    assert args.interface == "eth0"


def test_subcommand_interface_not_clobbered():
    args = cli.build_parser().parse_args(["-i", "eth0", "run"])
    assert args.interface == "eth0"


def test_core_import_does_not_load_streamlit_or_scapy():
    code = ("import sys, netmonitor.cli, netmonitor.database, "
            "netmonitor.data_aggregator, netmonitor.dns_resolver, netmonitor.formatting; "
            "print(any(m in sys.modules for m in ('streamlit', 'scapy', 'pandas')))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         check=True, env={"PYTHONPATH": ":".join(sys.path)})
    assert out.stdout.strip() == "False"


def test_dashboard_launcher_does_not_import_streamlit():
    _dashboard()
    code = "import sys, netmonitor.dashboard; print('streamlit' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         check=True, env={"PYTHONPATH": ":".join(sys.path)})
    assert out.stdout.strip() == "False"


def test_dashboard_subcommand_without_dashboard_package(monkeypatch, capsys):
    # None in sys.modules makes the import raise ImportError
    import netmonitor
    monkeypatch.setitem(sys.modules, "netmonitor.dashboard", None)
    monkeypatch.delattr(netmonitor, "dashboard", raising=False)
    assert cli.main(["dashboard"]) == 1
    assert "not included" in capsys.readouterr().err


def test_dashboard_reports_missing_dependencies(monkeypatch, capsys):
    dashboard = _dashboard()
    monkeypatch.setattr(dashboard, "missing_dependencies", lambda: ["streamlit"])
    assert dashboard.launch() == 1
    assert "netmonitor[dashboard]" in capsys.readouterr().err


def test_dashboard_command_line():
    dashboard = _dashboard()
    cmd = dashboard.build_command(port=9000, address="0.0.0.0")
    assert cmd[1:4] == ["-m", "streamlit", "run"]
    assert cmd[4] == dashboard.APP_PATH
    assert cmd[-4:] == ["--server.port", "9000", "--server.address", "0.0.0.0"]


def _export(tmp_path, *options):
    """Export three connections, one per hour from 08:00, and return the CSV rows."""
    db, output = tmp_path / "x.db", tmp_path / "out.csv"
    NetworkDatabase(str(db)).insert_batch([
        {"timestamp": datetime(2026, 12, 1, hour).timestamp(), "app_name": f"café,{hour}", "pid": 7,
         "source_ip": "10.0.0.1", "dest_ip": "1.1.1.1", "protocol": "TCP", "source_port": 5000,
         "dest_port": 443, "packet_size": hour}
        for hour in (8, 9, 10)
    ])
    assert cli.main(["export", "--db", str(db), "--output", str(output), *options]) == 0
    with open(output, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


@pytest.fixture
def db_env(monkeypatch):
    # main() sets this variable; let monkeypatch restore it
    monkeypatch.setenv(paths.ENV_DB, "")


def test_export_writes_header_and_rows(tmp_path, db_env):
    rows = _export(tmp_path)
    assert list(rows[0]) == cli.EXPORT_COLUMNS
    assert [row["app_name"] for row in rows] == ["café,8", "café,9", "café,10"]
    assert datetime.fromisoformat(rows[0]["timestamp"]) == datetime(2026, 12, 1, 8).astimezone()
    assert rows[0]["dest_port"] == "443" and rows[0]["packet_size"] == "8"


@pytest.mark.parametrize("options, sizes", [
    (["--since", "2026-12-01T09:00:00"], ["9", "10"]),
    (["--until", "2026-12-01T09:00:00"], ["8", "9"]),
    (["--since", "2026-12-01T08:30:00", "--until", "2026-12-01T09:30:00"], ["9"]),
    (["--since", "2026-12-02"], []),
])
def test_export_time_range(tmp_path, db_env, options, sizes):
    assert [row["packet_size"] for row in _export(tmp_path, *options)] == sizes


def test_export_without_database_creates_nothing(tmp_path, db_env, capsys):
    db, output = tmp_path / "missing.db", tmp_path / "out.csv"
    assert cli.main(["export", "--db", str(db), "--output", str(output)]) == 1
    assert "No database" in capsys.readouterr().err
    assert not db.exists() and not output.exists()


def test_export_rejects_bad_ranges(tmp_path, db_env):
    with pytest.raises(SystemExit) as error:
        cli.main(["export", "--output", "x.csv", "--since", "yesterday"])
    assert error.value.code == 2
    NetworkDatabase(str(tmp_path / "x.db"))
    assert cli.main(["export", "--db", str(tmp_path / "x.db"), "--output", str(tmp_path / "x.csv"),
                     "--since", "2026-12-02", "--until", "2026-12-01"]) == 2
