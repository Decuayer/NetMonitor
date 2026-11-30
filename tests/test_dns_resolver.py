import pytest

from netmonitor.dns_resolver import DNSResolver


@pytest.fixture
def resolver():
    return DNSResolver()


@pytest.mark.parametrize("hostname, category", [
    ("rr3---sn-abc.googlevideo.youtube.com", "Streaming"),
    ("api.GitHub.com", "Development"),
    ("example.org", "Other"),
    (None, "Other"),
])
def test_categorize_domain(resolver, hostname, category):
    assert resolver.categorize_domain(hostname) == category


@pytest.mark.parametrize("ip, local", [
    ("127.0.0.1", True),
    ("10.1.2.3", True),
    ("192.168.0.1", True),
    ("172.20.0.1", True),
    ("172.32.0.1", False),
    ("fe80::1", True),
    ("8.8.8.8", False),
])
def test_is_local_ip(resolver, ip, local):
    assert resolver.is_local_ip(ip) is local
