import os

from netmonitor import paths

HOME = "/home/alice"


def test_root_uses_var_lib():
    assert paths.default_database_path(euid=0, environ={}, home=HOME) == \
        "/var/lib/netmonitor/network_monitor.db"


def test_user_defaults_to_local_share():
    assert paths.default_database_path(euid=1000, environ={}, home=HOME) == \
        "/home/alice/.local/share/netmonitor/network_monitor.db"


def test_user_honours_xdg_data_home():
    env = {"XDG_DATA_HOME": "/data/xdg"}
    assert paths.default_database_path(euid=1000, environ=env, home=HOME) == \
        "/data/xdg/netmonitor/network_monitor.db"


def test_relative_xdg_data_home_is_ignored():
    env = {"XDG_DATA_HOME": "relative/dir"}
    assert paths.default_database_path(euid=1000, environ=env, home=HOME) == \
        "/home/alice/.local/share/netmonitor/network_monitor.db"


def test_env_override_wins_even_for_root(tmp_path):
    target = str(tmp_path / "custom.db")
    assert paths.default_database_path(euid=0, environ={paths.ENV_DB: target}) == target


def test_reader_falls_back_to_system_db():
    system_db = "/var/lib/netmonitor/network_monitor.db"
    got = paths.reader_database_path(euid=1000, environ={}, home=HOME,
                                     exists=lambda p: p == system_db)
    assert got == system_db


def test_reader_prefers_own_db():
    own = "/home/alice/.local/share/netmonitor/network_monitor.db"
    got = paths.reader_database_path(euid=1000, environ={}, home=HOME,
                                     exists=lambda p: True)
    assert got == own


def test_reader_without_any_db_uses_own_path():
    got = paths.reader_database_path(euid=1000, environ={}, home=HOME,
                                     exists=lambda p: False)
    assert got == "/home/alice/.local/share/netmonitor/network_monitor.db"


def test_ensure_parent_dir_creates_private_dir(tmp_path):
    db = tmp_path / "a" / "b" / "x.db"
    paths.ensure_parent_dir(str(db))
    assert db.parent.is_dir()
    assert (os.stat(db.parent).st_mode & 0o777) == 0o700
