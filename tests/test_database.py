import time

from netmonitor.database import NetworkDatabase


def _pkt(app, size, ts=None, category="Other"):
    return {"timestamp": ts if ts is not None else time.time(), "app_name": app,
            "source_ip": "192.168.1.10", "dest_ip": "1.1.1.1", "protocol": "TCP",
            "source_port": 50000, "dest_port": 443, "packet_size": size,
            "category": category}


def test_insert_and_aggregate(tmp_path):
    db = NetworkDatabase(str(tmp_path / "sub" / "t.db"))
    db.insert_batch([_pkt("Firefox", 100, category="Streaming"),
                     _pkt("Firefox", 50), _pkt("curl", 30), _pkt("Unknown", 999)])
    db.insert_connection(_pkt("curl", 5))

    assert db.get_connection_count() == 5
    assert db.get_total_bandwidth() == 1184
    assert db.get_top_apps_by_bandwidth() == [("Firefox", 150), ("curl", 35)]
    assert dict(db.get_bandwidth_by_category())["Streaming"] == 100
    assert len(db.get_recent_connections(limit=2)) == 2


def test_cleanup_old_data(tmp_path):
    db = NetworkDatabase(str(tmp_path / "t.db"))
    old = time.time() - 10 * 86400
    db.insert_batch([_pkt("a", 1, ts=old), _pkt("b", 1)])
    assert db.cleanup_old_data(days=7) == 1
    assert db.get_connection_count() == 1


def test_empty_batch_is_noop(tmp_path):
    db = NetworkDatabase(str(tmp_path / "t.db"))
    db.insert_batch([])
    assert db.get_connection_count() == 0
    assert db.get_total_bandwidth() == 0
