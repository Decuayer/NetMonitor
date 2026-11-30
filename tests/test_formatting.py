import pytest

from netmonitor.formatting import categorize_unknown_app, format_bytes


@pytest.mark.parametrize("value, expected", [
    (None, "0 B"),
    (0, "0 B"),
    (512, "512.00 B"),
    (2048, "2.00 KB"),
    (5 * 1024 ** 3, "5.00 GB"),
])
def test_format_bytes(value, expected):
    assert format_bytes(value) == expected


def test_categorize_unknown_app():
    assert categorize_unknown_app("10.0.0.5", "") == "Local Network"
    assert categorize_unknown_app("8.8.8.8", None) == "Unknown"
    assert categorize_unknown_app("1.2.3.4", "lhr25s34-in-f14.1e100.GOOGLE.com") == "Google Services"
    assert categorize_unknown_app("1.2.3.4", "example.org") == "Unknown"
