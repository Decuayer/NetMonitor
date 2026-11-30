from netmonitor import platform_support as ps

PROC_NET_ROUTE = """\
Iface\tDestination\tGateway \tFlags\tRefCnt\tUse\tMetric\tMask\t\tMTU\tWindow\tIRTT
wlp2s0\t00000000\t0101A8C0\t0003\t0\t0\t600\t00000000\t0\t0\t0
enp3s0\t00000000\t0100000A\t0003\t0\t0\t100\t00000000\t0\t0\t0
enp3s0\t0000000A\t00000000\t0001\t0\t0\t100\t00FFFFFF\t0\t0\t0
"""


def test_proc_net_route_picks_lowest_metric_default():
    assert ps.parse_proc_net_route(PROC_NET_ROUTE) == "enp3s0"


def test_proc_net_route_ignores_down_routes():
    text = PROC_NET_ROUTE.replace("enp3s0\t00000000\t0100000A\t0003",
                                  "enp3s0\t00000000\t0100000A\t0002")
    assert ps.parse_proc_net_route(text) == "wlp2s0"


def test_proc_net_route_without_default():
    header = PROC_NET_ROUTE.splitlines()[0]
    assert ps.parse_proc_net_route(header + "\n") is None


def test_route_get_default_macos():
    out = """   route to: default
destination: default
       mask: default
    gateway: 192.168.1.1
  interface: en0
      flags: <UP,GATEWAY,DONE,STATIC,PRCLONING>
"""
    assert ps.parse_route_get_default(out) == "en0"


def test_default_interface_env_override(monkeypatch):
    monkeypatch.setenv("NETMONITOR_INTERFACE", "eth9")
    assert ps.default_interface() == "eth9"


def test_parse_lsof_output():
    assert ps.parse_lsof_output("p1234\ncfirefox\nn*:443\n") == (1234, "firefox")
    assert ps.parse_lsof_output("") == (None, None)
    assert ps.parse_lsof_output("pnotanumber\ncfoo\n") == (None, None)


LOCAL = {"192.168.1.10", "fe80::1"}


def test_local_side_outgoing():
    pkt = {"source_ip": "192.168.1.10", "source_port": 50000,
           "dest_ip": "93.184.216.34", "dest_port": 443}
    assert ps.local_side(pkt, LOCAL) == (50000, "93.184.216.34", 443)


def test_local_side_incoming():
    pkt = {"source_ip": "93.184.216.34", "source_port": 443,
           "dest_ip": "192.168.1.10", "dest_port": 50000}
    assert ps.local_side(pkt, LOCAL) == (50000, "93.184.216.34", 443)


def test_local_side_unknown_addresses_default_to_outgoing():
    pkt = {"source_ip": "1.1.1.1", "source_port": 1,
           "dest_ip": "2.2.2.2", "dest_port": 2}
    assert ps.local_side(pkt, set()) == (1, "2.2.2.2", 2)


STATUS = """Name:\tpython3
Uid:\t998\t998\t998\t998
CapInh:\t0000000000003000
CapPrm:\t0000000000003000
CapEff:\t0000000000003000
CapBnd:\t0000000000003000
CapAmb:\t0000000000003000
"""


def test_parse_cap_eff_ambient_net_caps():
    mask = ps.parse_cap_eff(STATUS)
    assert mask & (1 << ps.CAP_NET_RAW)
    assert mask & (1 << ps.CAP_NET_ADMIN)
    assert ps.parse_cap_eff("Name:\tx\n") == 0


def test_capture_privileges_from_capability(monkeypatch):
    monkeypatch.setattr(ps, "is_root", lambda: False)
    monkeypatch.setattr(ps, "effective_capabilities", lambda: 1 << ps.CAP_NET_RAW)
    assert ps.has_capture_privileges()
    monkeypatch.setattr(ps, "effective_capabilities", lambda: 1 << ps.CAP_NET_ADMIN)
    assert not ps.has_capture_privileges()
