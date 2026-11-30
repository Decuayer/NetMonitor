import subprocess
import sys

from netmonitor import cli, dashboard, paths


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
    code = ("import sys, netmonitor.cli, netmonitor.dashboard, netmonitor.database, "
            "netmonitor.data_aggregator, netmonitor.dns_resolver, netmonitor.formatting; "
            "print(any(m in sys.modules for m in ('streamlit', 'scapy', 'pandas')))")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         check=True, env={"PYTHONPATH": ":".join(sys.path)})
    assert out.stdout.strip() == "False"


def test_dashboard_reports_missing_dependencies(monkeypatch, capsys):
    monkeypatch.setattr(dashboard, "missing_dependencies", lambda: ["streamlit"])
    assert dashboard.launch() == 1
    assert "netmonitor[dashboard]" in capsys.readouterr().err


def test_dashboard_command_line():
    cmd = dashboard.build_command(port=9000, address="0.0.0.0")
    assert cmd[1:4] == ["-m", "streamlit", "run"]
    assert cmd[4] == dashboard.APP_PATH
    assert cmd[-4:] == ["--server.port", "9000", "--server.address", "0.0.0.0"]
