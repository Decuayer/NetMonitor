from netmonitor.data_aggregator import DataAggregator


def test_aggregates_by_app_category_and_direction():
    agg = DataAggregator()
    agg.add_packet({"app_name": "Firefox", "category": "Streaming", "packet_size": 100,
                    "source_ip": "192.168.1.10"})
    agg.add_packet({"app_name": "Firefox", "category": "Streaming", "packet_size": 300,
                    "source_ip": "93.184.216.34"})
    agg.add_packet({"app_name": "curl", "category": "Other", "packet_size": 50,
                    "source_ip": "10.0.0.2"})

    stats = agg.get_current_stats()
    assert stats["total_packets"] == 3
    assert stats["total_upload"] == 150
    assert stats["total_download"] == 300
    assert agg.get_top_apps(limit=1) == [("Firefox", 400)]
    assert agg.get_bandwidth_by_category()[0] == ("Streaming", 400)
    assert agg.get_app_details("curl")["packet_count"] == 1

    agg.reset_stats()
    assert agg.get_current_stats()["total_packets"] == 0
    assert agg.get_recent_packets() == []
