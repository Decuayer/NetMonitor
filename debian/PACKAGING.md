# netmonitor Debian packaging

A source package for Ubuntu 24.04 (noble) that can be uploaded to a PPA.
This document explains what each file under `debian/` does and **why it is
written the way it is**. It lives inside `debian/` because, with the
`3.0 (quilt)` format, everything outside `debian/` must come from the
upstream tarball (see below).

## Overview

```
upstream (git tag v0.1.0)  ──git archive──>  netmonitor_0.1.0.orig.tar.gz
debian/                    ──dpkg-source──>  netmonitor_0.1.0-1~ppa1.debian.tar.xz
                                              netmonitor_0.1.0-1~ppa1.dsc
dpkg-buildpackage ──> netmonitor_0.1.0-1~ppa1_all.deb
```

**Version `0.1.0-1~ppa1`:**
- `0.1.0` is the upstream version (same as `src/netmonitor/__init__.py`).
- `-1` is the Debian revision.
- `~ppa1`: the tilde makes the version sort *lower*, i.e.
  `0.1.0-1~ppa1 < 0.1.0-1`. If the package ever enters the official archive
  as `0.1.0-1`, PPA users are upgraded to the official version automatically.

**Architecture `all`:** the package is pure Python with no compiled code.
A single `.deb` works on amd64, arm64 and every other architecture.

## Files

### `debian/control`: source and binary package definition
- **`Build-Depends`**
  - `debhelper-compat (= 13)`: selects the debhelper behaviour level.
    The modern replacement for a separate `debian/compat` file.
  - `dh-sequence-python3`: adds `dh_python3` to the sequence. The old way
    was `--with python3`; this does the same thing as a build dependency.
  - `dh-sequence-installsysusers`: in compat 13, `dh_installsysusers` is
    **not in the default sequence** (it will be in compat 14). Without this
    line `netmonitor.sysusers` was silently ignored; we caught it by
    reading the build output.
  - `pybuild-plugin-pyproject`: lets pybuild build via `pyproject.toml`
    (PEP 517). The project has no `setup.py`.
  - `python3-psutil <!nocheck>`, `python3-pytest <!nocheck>`: only needed
    for the tests run during the build. The `<!nocheck>` profile makes them
    unnecessary when tests are disabled (`DEB_BUILD_PROFILES=nocheck`).
  - scapy is **not** a build dependency: no test imports scapy.
- **`Depends: ${python3:Depends}`**: `dh_python3` maps the `scapy` and
  `psutil` dependencies from `pyproject.toml` to the archive packages
  `python3-scapy` and `python3-psutil` on its own. Writing them by hand
  would be duplication; we verified they appear in the resulting `.deb`.
  The `[dashboard]` extra is not part of this mapping.
- **`Recommends: tcpdump`**: on Linux scapy compiles the `tcp or udp` BPF
  filter with tcpdump. Without tcpdump the code falls back to unfiltered
  capture: it works, but uses more CPU. "Should normally be there but is
  not required" is exactly what Recommends means.
- **`Suggests: lsof`**: only a fallback for process mapping. It is of little
  use anyway because the service does not run as root.
- **`Rules-Requires-Root: no`**: the build needs no fakeroot; all file
  ownership is root:root.
- **`Section: net`**, **`Standards-Version: 4.6.2`**: the policy version
  known to noble's lintian.
- There is **no** `Testsuite: autopkgtest` field: dpkg-source adds it
  itself from `debian/tests/control`. Writing it by hand triggered the
  lintian warning `unnecessary-testsuite-autopkgtest-field`.

### `debian/rules`: the build
```make
%:
	dh $@ --buildsystem=pybuild
```
dh and pybuild do all the work: build the wheel, run the tests with pytest,
install into `debian/netmonitor/`. There are two customisations:

1. **`execute_after_dh_auto_install`: removes the dashboard.** After
   installation `netmonitor/dashboard/` is deleted. The glob (`python3*`)
   is required: at this point the files are under
   `python3.12/dist-packages`; `dh_python3` moves them to
   `python3/dist-packages` later. On the first attempt the path was wrong
   and the dashboard ended up in the package; we caught it with
   `dpkg-deb -c`. We use `execute_after_` instead of `override_` because we
   are not replacing the command, only appending a step after it
   (debhelper ≥ 12.8).
2. **`override_dh_installsystemd`: `--no-enable`.** Having a traffic
   listener start on its own when the package is installed would be wrong
   from a privacy point of view; the administrator should turn it on with
   `systemctl enable --now`.
   - `--no-start` was **deliberately not added.** That option also removes
     the "stop on removal" and "restart on upgrade" steps from prerm. On
     the first attempt we saw that prerm did not stop the service.
   - `--no-enable` alone is enough, because `deb-systemd-invoke` does not
     start a disabled unit. On installation the message "netmonitor.service
     is a disabled or a static unit, not starting it" is printed.

### `debian/changelog`
Holds the version, the target distribution (`noble`) and the maintainer;
`dpkg` reads the version from here. When uploading to a PPA, the
distribution field decides which series Launchpad builds for. New versions
are added with `dch -i`.

### `debian/copyright`: DEP-5
Machine-readable format. The licence is called **`Expat`** in DEP-5/SPDX
because the name "MIT" is ambiguous (there are several MIT variants);
Debian uses the name Expat for this text. The licence text is identical to
`LICENSE` at the repository root (checked with diff). There is a separate
paragraph for `debian/*`; the packaging licence may differ from upstream's.

### `debian/source/format`: `3.0 (quilt)`
A source package consists of two parts: the unmodified upstream tarball
(`.orig.tar.gz`) and the `debian/` directory (`.debian.tar.xz`). Changes to
upstream code live as quilt patches under `debian/patches/`. This release
has no patches: the required code changes (capability check, tolerating a
missing dashboard) were committed upstream and tagged. Where possible, that
is the right approach.

The `native` format was not used: it means "upstream and the package are
the same thing" and cannot carry a Debian revision (`-1`).

### `debian/watch`: finding new upstream releases
`uscan` lists the `vX.Y.Z` tags via the GitHub API, downloads the newest one
and names it `netmonitor-X.Y.Z.tar.gz`. The API is used instead of the HTML
tags page because that page is rendered with JavaScript. **Not verified:**
the `v0.1.0` tag has not been pushed to GitHub yet.

### `debian/tests/control`: autopkgtest
Tests the installed package, not the build tree. Three tests:

| Test | What it checks | Restrictions |
|---|---|---|
| `netmonitor --version && netmonitor info` | The CLI is installed and starts | `superficial`: smoke test only |
| `unittests` | Upstream pytest tests, against the **installed** package | `allow-stderr` |
| `service` | The service runs as the `netmonitor` user, CapEff is exactly `0x3000` (NET_ADMIN + NET_RAW), the DB is created | `needs-root`, `isolation-container`: needs a real systemd |

`unittests` copies the tests to a temporary directory. If they ran in the
source tree we could not be sure Python imports the installed package
rather than `./src`. Since the dashboard is not in the package, the
dashboard tests are skipped with `importorskip`.

### `debian/netmonitor.service`: capture without root
- **`User=netmonitor`**: a fixed system user. We chose this over
  `DynamicUser=` because:
  - With DynamicUser the data lives under `/var/lib/private/`, inaccessible
    to anyone but root.
  - A fixed user and group let the administrator add users to the
    `netmonitor` group so they can read the database (e.g. with a
    separately installed dashboard).
- **`AmbientCapabilities=CAP_NET_RAW CAP_NET_ADMIN`**: only two
  capabilities instead of root.
  - `CAP_NET_RAW` opens the AF_PACKET socket; that is the capture itself.
  - `CAP_NET_ADMIN` puts the interface into promiscuous mode.
  - They must be "ambient": `/usr/bin/python3` carries no file
    capabilities, so ordinary (permitted) capabilities are dropped on
    `exec`. Ambient capabilities survive exec.
- **`CapabilityBoundingSet=`** is the same two capabilities. The process
  cannot gain more by any route. **`NoNewPrivileges=yes`** prevents
  escalation through setuid binaries.
- **Code side:** `monitor.py` used to say "exit if you are not root". It now
  checks the CAP_NET_RAW bit (13) in the `CapEff` mask from
  `/proc/self/status` (`platform_support.has_capture_privileges()`).
- **`StateDirectory=netmonitor`**, **`StateDirectoryMode=0750`**,
  **`UMask=0027`**: systemd creates `/var/lib/netmonitor` on the user's
  behalf. The directory is 0750 and the DB 0640; only the `netmonitor`
  group can read it. Captured traffic is sensitive data.
- **`Environment=NETMONITOR_DB=...`**: for a non-root user the code writes
  the database to the XDG path. Since the service user's home is
  `/var/lib/netmonitor`, that path would be
  `/var/lib/netmonitor/.local/share/...`. The environment variable pins it.
- **`PYTHONUNBUFFERED=1`**: output reaches the journal without delay.
- **Hardening:** `ProtectSystem=strict`, `ProtectHome`, `PrivateTmp`,
  `PrivateDevices`, `RestrictAddressFamilies` (including AF_PACKET),
  `SystemCallFilter=@system-service`…
  - **`ProtectProc=` is deliberately absent**: process mapping has to see
    other processes' `/proc` entries.
  - `MemoryDenyWriteExecute=` was not added: risk of incompatibility with
    Python/ctypes.
- **Interface selection:** a `systemctl edit netmonitor` drop-in instead of
  an `/etc/default` file. This is systemd's native mechanism and adds no
  extra conffile to the package.

**Known limitation:** mapping a packet to a process requires reading
`/proc/<pid>/fd`. For other users' processes the kernel needs **two**
capabilities: `CAP_DAC_READ_SEARCH` to get past the directory's 0500
permissions (DAC check in `proc_fd_permission`) and `CAP_SYS_PTRACE` for
the ptrace access check on the fd links. As a result the service records
almost all traffic as "Unknown" by default, root's included. Neither
capability is granted: `CAP_SYS_PTRACE` allows reading other processes'
memory and `CAP_DAC_READ_SEARCH` allows reading any file. README.Debian
contains a drop-in for administrators who accept that.

The drop-in was tested in an LXD container (noble, arm64), with curl
traffic from root and from a separate unprivileged user:

| Service capabilities | CapEff | Packets mapped to a process |
|---|---|---|
| default (`NET_RAW`, `NET_ADMIN`) | `0x3000` | 0 of 3960 (all "Unknown") |
| + `CAP_SYS_PTRACE` | `0x83000` | 0 of 4020 (all "Unknown") |
| + `CAP_SYS_PTRACE` + `CAP_DAC_READ_SEARCH` | `0x83004` | 3797 of 3850 (98.6%; curl of both users) |

The first version of the drop-in granted only `CAP_SYS_PTRACE` and did not
work; this test found that. The same lookup run directly with
`setpriv` and each capability alone confirmed that both are required.

### `debian/netmonitor.sysusers`
```
u netmonitor - "Network traffic monitor" /var/lib/netmonitor
```
systemd-sysusers format. `dh_installsysusers` installs the file as
`/usr/lib/sysusers.d/netmonitor.conf` and adds a `systemd-sysusers` call to
postinst. Being declarative, it is simpler and less error-prone than
hand-written `adduser` postinst code. The UID/GID are assigned dynamically
(`-`); the shell defaults to `nologin`.

### `debian/netmonitor.postrm`
Deletes `/var/lib/netmonitor` on purge; leaves it alone on remove. Per
policy, `remove` keeps user data and `purge` cleans up everything. The
system user is not deleted: this is common practice in Debian, because
files owned by that UID may remain elsewhere and reusing the UID would be a
security problem. The `#DEBHELPER#` line is where debhelper inserts the
snippets it generates (systemd purge cleanup).

### `debian/netmonitor.1` + `debian/netmonitor.manpages`
Policy requires a man page for every program in `/usr/bin` (otherwise
lintian reports `no-manual-page`). The `.manpages` file tells
`dh_installman` what to install. Lintian's pedantic `maintainer-manual-page`
tag (`P:`) is deliberately left as is. It only says that the man page is
maintained in `debian/` rather than shipped by upstream, and suggests
forwarding it. Here upstream and the packaging live in the same repository
and the page documents Debian-specific behaviour (the service, the
missing dashboard), so moving it would gain nothing. Pedantic tags are not
reported by default and do not block a PPA or archive upload. An override
would only hide the information, so none is added.

### `debian/netmonitor.docs`
Installs `README.md` under `/usr/share/doc/netmonitor/`.

### `debian/README.Debian`
Debian-specific information for users: how to enable the service, who can
access the data, the CAP_SYS_PTRACE trade-off and **why the dashboard is not
in the package**. In short:
- Streamlit is not in the archive. A package can only depend on packages
  apt can install, so the dashboard could never work with this package.
- Packaging Streamlit and its large dependency tree (including the JS
  frontend) is disproportionate work for an optional viewer.
- Installing code that cannot be imported would only produce errors.

The dashboard is installed into a separate venv and only reads the database
written by the service. In that case `netmonitor dashboard` points the user
to README.Debian.

## Alternatives considered and not chosen

| Alternative | Why it was not chosen |
|---|---|
| Package name `python3-netmonitor` | This is an application, not a library. Debian Python policy uses the `python3-*` name for modules meant to be imported. |
| Installing the module privately under `/usr/share/netmonitor` | The path Python policy prefers for applications. But it needs an extra launcher script; for a first release public `dist-packages` is sufficient and common. A candidate for improvement. |
| `DynamicUser=yes` | Data lives in `/var/lib/private`, readable only by root; sharing with the dashboard becomes harder. |
| The dashboard in a second binary package with `Depends: streamlit` | Depending on packages that are not in the archive makes it uninstallable; Launchpad would build it but nobody could install it. |
| Starting the service automatically on install | A traffic listener should start on an explicit administrator decision. |

## Building and verifying

```bash
# upstream tarball (from the tag, reproducible, without debian/)
git archive --format=tar.gz --prefix=netmonitor-0.1.0/ \
    -o ../netmonitor_0.1.0.orig.tar.gz v0.1.0 . ':!debian'

dpkg-buildpackage -us -uc        # binary + source, unsigned
lintian -I --pedantic ../netmonitor_0.1.0-1~ppa1_*.changes

# Uploading to a PPA: signed source package (Launchpad builds the binary itself)
debuild -S -sa                   # -sa: include the orig tarball on the first upload
dput ppa:<user>/<ppa> ../netmonitor_0.1.0-1~ppa1_source.changes
```

`':!debian'` excludes the packaging directory: `debian/` is committed to the
same repository, but the orig tarball should contain upstream sources only
(with `3.0 (quilt)` a `debian/` inside it would be replaced anyway).

Always upload the **same** orig tarball to Launchpad for a given upstream
version. Once it has been uploaded, an upload with a different checksum is
rejected.

Checks performed on this machine (Ubuntu 24.04, arm64):
- `dpkg-buildpackage`: succeeded. 59 tests passed during the build.
  Run with `-d` because `build-essential` is not installed; an arch:all
  package does not use a compiler.
- `lintian --pedantic`: only `P: maintainer-manual-page`.
- `.deb` contents: no dashboard; sysusers, service and man page present.
  Depends: `python3-psutil, python3-scapy, systemd | ...`.
- Installation: user created, service disabled and not started,
  `netmonitor dashboard` printed the redirect message.
- `debian/tests/service` (by hand): passed. The service ran as uid 988,
  CapEff `0x3000`, 574 packets captured within a few seconds. Directory/file
  permissions 0750/0640.
- `debian/tests/unittests` (by hand, against the installed package):
  56 passed, 3 skipped (dashboard).
- `apt purge` while the service was running: prerm stopped it;
  `/var/lib/netmonitor` and the unit were removed.
- `sbuild` in a clean noble arm64 chroot (`sbuild-createchroot`, schroot
  mode, with noble-updates and noble-security): succeeded, 59 tests passed
  during the build. lintian `-I --pedantic` on the result: only
  `P: maintainer-manual-page`.
- `autopkgtest` with the LXD backend (`autopkgtest/ubuntu/noble/arm64`
  image), against the sbuild-built `.deb`: `command1` PASS (superficial),
  `unittests` PASS (56 passed, 3 skipped), `service` PASS (real systemd
  in a container).
- Process-attribution drop-in: see *Known limitation* above.
- **Not done:** `uscan` (needs the `v0.1.0` tag on GitHub), a signed
  source upload, a build on amd64.
