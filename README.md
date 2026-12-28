# NetMonitor

A per-application network traffic monitor for Linux and macOS, with a command-line capture tool and an optional web dashboard.

## Overview

NetMonitor captures TCP and UDP packets, matches them to local processes where the system allows it, looks up hostnames and stores the results in a local SQLite database. An optional Streamlit dashboard shows which applications and destinations use the most traffic.

Use it only on networks you own or are allowed to monitor.

> **The dashboard has no login.** Anyone who can open it can see the captured traffic. Run it only on localhost, which is the default. Do not use `--address` to expose it to a network.

## Status

**Work in progress.** Version 0.1.0 is the first packaged release.

| Part | Verification |
|---|---|
| Unit tests | 59 passed on macOS with Python 3.12 (2026-12-28) |
| Debian package | Built and tested on Ubuntu 24.04 arm64, see [`debian/PACKAGING.md`](debian/PACKAGING.md); amd64 build not tested |
| Live capture on macOS | Not tested for this README |
| Dashboard | Not tested for this README; no automated tests for the page |

## Features

- Capture of IPv4 TCP and UDP traffic on the default or a chosen interface
- Process lookup through `psutil`, with `lsof` as a fallback
- Reverse DNS lookup and keyword-based traffic categories
- Local SQLite history
- `run`, `info` and `dashboard` commands
- Optional dashboard with bandwidth over time, top applications, categories, destinations and protocols
- Debian package with a systemd service that captures without root

## Architecture

```mermaid
flowchart LR
  NET["Network interface"] --> SNIFF["Packet sniffer<br/>scapy"]
  SNIFF --> PROC["Monitor<br/>process + DNS + category"]
  PROC --> DB[("SQLite")]
  PROC --> AGG["In-memory statistics"]
  DB --> DASH["Streamlit dashboard<br/>separate process"]
```

The dashboard runs in its own process, so it reads the database and not the monitor's in-memory statistics.

## Tech Stack

- **Core:** Python 3.8+, scapy, psutil, SQLite
- **Dashboard:** Streamlit, pandas, NumPy
- **Tests and packaging:** pytest, setuptools, debhelper, systemd

## Getting Started

```bash
git clone https://github.com/Decuayer/NetMonitor.git
cd NetMonitor
python3 -m venv .venv
source .venv/bin/activate
pip install '.[dashboard]'
```

Check the detected interface and database path:

```bash
netmonitor info
```

Start capturing. This needs root, or `CAP_NET_RAW` on Linux:

```bash
sudo .venv/bin/netmonitor run
```

On Linux, a normal user's dashboard finds the root database automatically if that user has no database and may read the file. Otherwise pass the same path to both commands with `--db`:

```bash
netmonitor dashboard          # http://127.0.0.1:8501, this computer only
```

Export the captured traffic to CSV, all of it or a time range:

```bash
netmonitor export --output traffic.csv
netmonitor export --output morning.csv --since 2026-12-01T08:00:00 --until 2026-12-01T12:00:00
```

Run the tests:

```bash
pip install -e '.[test]'
pytest
```

## Known Limitations

- The dashboard has no login or access control and must stay on localhost.
- IPv4 only; IPv6 traffic is not recorded.
- Windows is not supported.
- Without extra privileges, most traffic of other users' processes appears as "Unknown". This includes the default Debian service.
- Categories depend on reverse DNS names and simple keywords, so many connections end up in "Other".
- Reverse DNS lookups send the observed IP addresses to your configured DNS resolver.
- The database has no automatic retention and grows while the monitor runs.
- The Debian package does not include the dashboard.

## Roadmap

1. Continuous integration on Linux and macOS
2. Automatic data retention
3. IPv6 support
4. Option to turn off reverse DNS
5. CSV export command
6. Dashboard smoke test

## Contributors

- Demir Cücü

## License

[MIT](LICENSE)
