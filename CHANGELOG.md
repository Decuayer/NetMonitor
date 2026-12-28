# Changelog

All notable changes to this project are documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- `netmonitor export --output FILE` writes the captured traffic to a CSV file,
  optionally limited with `--since` and `--until`.

## [0.1.0] - 2026-12-01

First packaged release.

### Added
- Linux support alongside macOS: default-interface detection
  (`/proc/net/route`, `route get default`, `NETMONITOR_INTERFACE`), process
  mapping via psutil, fallback to unfiltered capture when the BPF filter
  cannot be compiled.
- Installable `netmonitor` Python package (`pyproject.toml`, src layout) with
  a `netmonitor` command: `run`, `info` and `dashboard` subcommands.
- Optional `[dashboard]` extra; the Streamlit dashboard is a separate
  subpackage and the monitor no longer requires Streamlit.
- Capture without root: a process with `CAP_NET_RAW` is accepted.
- Debian packaging for Ubuntu 24.04 (noble): systemd service running as the
  `netmonitor` system user with only `CAP_NET_RAW` and `CAP_NET_ADMIN`,
  hardened unit, man page, autopkgtests.
- Network-free unit test suite.

### Changed
- The database location is resolved at runtime: `$NETMONITOR_DB` / `--db`,
  `/var/lib/netmonitor` as root, otherwise `$XDG_DATA_HOME/netmonitor`.
- Incoming packets are attributed via their local (destination) port.

### Fixed
- The privilege hint names both capabilities needed to attribute other
  users' traffic to processes (`CAP_SYS_PTRACE` and `CAP_DAC_READ_SEARCH`).

### Known limitations
- Without `CAP_SYS_PTRACE` and `CAP_DAC_READ_SEARCH` (not granted by the
  Debian service by default), almost all traffic is attributed as "Unknown".
  See `debian/README.Debian` for an opt-in drop-in.
- The Debian package does not include the dashboard because Streamlit is not
  in the Ubuntu archive.

[0.1.0]: https://github.com/Decuayer/NetMonitor/releases/tag/v0.1.0
