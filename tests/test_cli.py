import subprocess
import sys

import pytest

from netmonitor import cli, paths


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
