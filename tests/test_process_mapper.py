import pytest

pytest.importorskip("psutil")

from netmonitor.process_mapper import ProcessMapper  # noqa: E402


@pytest.mark.parametrize("raw, app", [
    ("Google Chrome Helper", "Chrome"),   # macOS
    ("zoom.us", "Zoom"),                  # macOS
    ("chrome", "Chrome"),                 # Linux
    ("firefox-bin", "Firefox"),           # Linux
    ("Isolated Web Co", "Firefox"),       # Linux, truncated comm
    ("python3.12", "Python"),
    ("capture-tool", "capture-tool"),     # must not partially match short keys
    ("Foo Helper", "Foo"),
    ("", "Unknown"),
])
def test_app_name_mapping(raw, app):
    assert ProcessMapper().get_app_name_from_process_name(raw) == app


def test_lookup_uses_cache_without_lsof(monkeypatch):
    mapper = ProcessMapper()
    mapper._use_lsof = False
    monkeypatch.setattr(mapper, "_refresh_connections",
                        lambda: {(50000, "1.1.1.1", 443): (42, "curl")})
    assert mapper.find_process_by_port(50000, "1.1.1.1", 443) == (42, "curl")
    assert mapper.find_process_by_port(50000) == (42, "curl")
    assert mapper.find_process_by_port(1) == (None, None)
