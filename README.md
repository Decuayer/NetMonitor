# 🌐 Network Monitor for Linux & macOS

A comprehensive network monitoring and analysis tool for Linux and macOS, similar to GlassWire or Little Snitch. Monitor real-time network traffic, identify bandwidth-consuming applications, and visualize your network activity with an elegant dashboard.

![Platform](https://img.shields.io/badge/Platform-Linux%20%7C%20macOS-blue)
![Python](https://img.shields.io/badge/Python-3.8%2B-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

## ✨ Features

- 🔍 **Real-time Packet Capture**: Monitor all TCP/UDP traffic on your system
- 📊 **Application Tracking**: Identify which apps are consuming bandwidth
- 🌐 **DNS Resolution**: Automatically resolve IP addresses to hostnames
- 🏷️ **Smart Categorization**: Categorize traffic (Streaming, Social Media, Development, etc.)
- 💾 **SQLite Database**: Store historical data for analysis
- 📈 **Live Dashboard**: Beautiful real-time web dashboard using Streamlit
- 🐧 **Linux & macOS**: Auto-detects the active interface on both platforms

## 🖼️ Screenshots

### Dashboard Overview
The dashboard provides real-time insights into your network activity:
- Live bandwidth monitoring
- Top applications by traffic
- Recent connections with details
- Category-based traffic analysis

## 🔧 Requirements

- **Operating System**: Linux (targets Ubuntu 24.04) or macOS 10.15+
- **Python**: 3.8 or higher
- **Permissions**: root (required for packet capture)
- **Optional**: `tcpdump`/libpcap on Linux for kernel-side BPF filtering,
  `lsof` as a fallback for process lookup

## 📦 Installation

```bash
pip install .                 # core: capture + SQLite storage (scapy, psutil)
pip install '.[dashboard]'    # + Streamlit dashboard (streamlit, pandas, numpy)
pip install '.[test]'         # + pytest
```

The dashboard is optional: the core package imports and runs without streamlit.

### Ubuntu / Debian package

The `netmonitor` .deb contains the core CLI and a systemd service that
captures **without root** (it only gets `CAP_NET_RAW`/`CAP_NET_ADMIN`):

```bash
sudo apt install ./netmonitor_0.1.0-1~ppa1_all.deb
sudo systemctl enable --now netmonitor      # not started automatically
sudo usermod -aG netmonitor "$USER"         # to read the captured data (re-login)
journalctl -u netmonitor -f
```

Choose the interface with `sudo systemctl edit netmonitor`:

```ini
[Service]
Environment=NETMONITOR_INTERFACE=wlp2s0
```

### Dashboard (installed separately)

Streamlit is not in the Ubuntu archive, so the .deb does **not** include the
dashboard. Install it into its own virtual environment:

```bash
sudo apt install python3-venv
python3 -m venv ~/.venvs/netmonitor-dashboard
~/.venvs/netmonitor-dashboard/bin/pip install \
    'netmonitor[dashboard] @ git+https://github.com/Decuayer/NetMonitor@v0.1.0'
~/.venvs/netmonitor-dashboard/bin/netmonitor dashboard \
    --db /var/lib/netmonitor/network_monitor.db
```

The venv is independent of the .deb; it only reads the database the service
writes (you must be in the `netmonitor` group).

## 🚀 Usage

### Step 1: Start the monitor (needs root, or use the systemd service above)

```bash
sudo netmonitor run            # or just: sudo netmonitor
sudo netmonitor run -i wlp2s0  # pick an interface explicitly
```

### Step 2: Start the dashboard (no root needed)

```bash
netmonitor dashboard           # http://127.0.0.1:8501
netmonitor dashboard --port 9000 --address 0.0.0.0
```

### Other commands

```bash
netmonitor info      # detected interface, database path, lsof availability
netmonitor --help
```

`python3 -m netmonitor` works the same way without the console script.

## 🏗️ Architecture

```
┌─────────────────┐
│ Packet Sniffer  │  ← Captures packets using scapy (auto-detected interface)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Packet Processor│  ← Enriches with process info, DNS, category
└────────┬────────┘
         │
         ├──────────────┐
         ▼              ▼
┌─────────────┐  ┌──────────────┐
│  Database   │  │ Aggregator   │  ← Real-time stats
│  (SQLite)   │  │ (In-Memory)  │
└─────────────┘  └──────┬───────┘
                        │
                        ▼
                 ┌──────────────┐
                 │  Dashboard   │  ← Streamlit UI
                 │ (Web Browser)│
                 └──────────────┘
```

## 📁 Project Structure

```
NetMonitor/
├── pyproject.toml
├── src/netmonitor/
│   ├── cli.py               # `netmonitor` entry point
│   ├── monitor.py           # Capture/processing orchestration
│   ├── packet_sniffer.py    # Packet capture using scapy
│   ├── process_mapper.py    # Maps ports to applications (psutil/lsof)
│   ├── platform_support.py  # Linux/macOS differences (interface, lsof, ...)
│   ├── dns_resolver.py      # DNS resolution and categorization
│   ├── database.py          # SQLite database operations
│   ├── paths.py             # Database location
│   ├── data_aggregator.py   # Real-time data aggregation
│   ├── formatting.py        # Shared display helpers
│   ├── config.py            # Configuration settings
│   └── dashboard/           # Optional Streamlit dashboard
│       ├── __init__.py      #   launcher (does not import streamlit)
│       └── app.py           #   Streamlit app
└── tests/                   # pytest unit tests (no network/root needed)
```

## ⚙️ Configuration

| Setting | How to change |
|---|---|
| Interface | `-i/--interface`, `$NETMONITOR_INTERFACE`, or `NETWORK_INTERFACE` in `config.py`; default is the interface of the default route |
| Database | `--db PATH` or `$NETMONITOR_DB` |
| Categories, filter, cache sizes | `src/netmonitor/config.py` |

### Database location

| Running as | Path |
|---|---|
| root | `/var/lib/netmonitor/network_monitor.db` |
| regular user | `$XDG_DATA_HOME/netmonitor/network_monitor.db` (default `~/.local/share/netmonitor/`) |

A regular user who has no database of their own (e.g. running only the
dashboard) reads the system database written by `sudo netmonitor run`.

### Finding Your Network Interface

```bash
netmonitor info      # shows the auto-detected interface
ip -br link          # Linux: eth0, enp3s0, wlp2s0, lo ...
ifconfig             # macOS: en0, en1, lo0 ...
```

## 🔍 How It Works

### 1. Packet Capture
The `PacketSniffer` uses **scapy** to capture network packets at the interface level. This needs root: on macOS to open the BPF devices, on Linux for raw (AF_PACKET) sockets. On Linux scapy compiles the `tcp or udp` filter with tcpdump/libpcap; if neither is installed, capture continues unfiltered and non-TCP/UDP packets are dropped in Python.

### 2. Process Mapping
The `ProcessMapper` uses **psutil** and **lsof** to map network connections to specific processes:
- `psutil.net_connections()`: Gets active connections with PIDs (reads `/proc` on Linux)
- `lsof -i :PORT`: Fallback when `lsof` is installed

The local end of each packet (source for outgoing, destination for incoming) is used for the lookup.

### 3. DNS Resolution
The `DNSResolver` performs reverse DNS lookups to convert IP addresses to hostnames and categorizes traffic based on domain keywords.

### 4. Data Storage
All captured traffic is stored in a **SQLite** database for historical analysis. The database includes indexes for efficient querying.

### 5. Real-time Dashboard
The **Streamlit** dashboard reads from both the in-memory aggregator (for live stats) and the database (for historical data), updating automatically every few seconds.

## 🐛 Troubleshooting

### Permission Denied Error

```
ERROR: Packet capture requires root privileges
```

**Solution**: `sudo netmonitor run`

### Interface Not Found

**Solution**: check `netmonitor info` and `ip -br link` / `ifconfig`, then pass `-i <iface>`.

### No Packets Captured

1. **Check if monitor is running with sudo**
2. **Verify interface is active**: `ip -br addr` (Linux) / `ifconfig en0` (macOS)
3. **Generate network traffic**: Open a browser, stream a video
4. **Check firewall settings** (macOS: System Settings → Network → Firewall)

### Dashboard Not Updating

1. **Ensure `sudo netmonitor run` is running**
2. **Check that packets are being captured** (watch terminal output)
3. **Refresh browser page**
4. **Verify dashboard refresh rate** in sidebar settings

### Missing Dependencies

```bash
pip install .                # core
pip install '.[dashboard]'   # dashboard
```

## 🔒 Security & Privacy

- ⚠️ **This tool captures network traffic**: Use responsibly and only on networks you own or have permission to monitor
- 🔐 **Requires root access**: Packet capture needs elevated privileges
- 💾 **Data is stored locally**: All captured data remains on your machine
- 🚫 **No external connections**: The tool doesn't send data anywhere

## 🎯 Use Cases

- 📊 **Bandwidth Monitoring**: Track which apps use the most data
- 🔍 **Network Debugging**: Identify unexpected connections
- 📈 **Usage Analysis**: Understand your network patterns
- 🎓 **Learning Tool**: Study network protocols and traffic patterns
- 🔐 **Security**: Detect suspicious outbound connections

## 🛠️ Advanced Usage

### Custom Categories

Edit `src/netmonitor/config.py` to add custom category keywords:

```python
CATEGORY_KEYWORDS = {
    "Streaming": ["youtube", "netflix", "twitch"],
    "Custom Category": ["example.com", "myservice"],
    # Add more categories...
}
```

### Database Queries

Access the SQLite database directly:

```bash
sqlite3 ~/.local/share/netmonitor/network_monitor.db   # or /var/lib/netmonitor/...

# Example queries
SELECT app_name, SUM(packet_size) as total FROM connections GROUP BY app_name;
SELECT category, COUNT(*) FROM connections GROUP BY category;
```

### Export Data

```bash
# Export to CSV
sqlite3 -header -csv /var/lib/netmonitor/network_monitor.db "SELECT * FROM connections;" > export.csv
```

## 📝 Known Limitations

- **Linux & macOS only**: Windows is not supported
- **IPv4 only**: IPv6 packets are not captured yet
- **Live dashboard stats**: the dashboard runs in its own process, so it shows database data rather than the monitor's in-memory statistics
- **Requires sudo**: Cannot run without elevated privileges
- **TCP/UDP Only**: Other protocols (ICMP, etc.) are not captured
- **DNS Caching**: Some DNS lookups may be cached, affecting categorization
- **Process Resolution**: Encrypted traffic (HTTPS) doesn't reveal application details beyond the process name

## 🤝 Contributing

Contributions are welcome! Areas for improvement:
- Support for additional network protocols
- Enhanced traffic categorization
- Export/reporting features
- Performance optimizations
- Windows support

## 📄 License

MIT License - See LICENSE file for details

## 🙏 Acknowledgments

- **scapy**: Powerful packet manipulation library
- **psutil**: Cross-platform process and system utilities
- **Streamlit**: Beautiful web app framework

## 📞 Support

If you encounter issues:
1. Check the troubleshooting section above
2. Verify you're running with sudo
3. Ensure all dependencies are installed
4. Check `netmonitor info` for the detected interface and database path

## 🧪 Development

```bash
pip install -e '.[test]'
pytest
```

---

**Made with ❤️ for network monitoring**

🌐 Happy Monitoring! 🌐
