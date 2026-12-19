# AMPROAM Toolkit

Version 0.2.0 | December 2026

## About

AMPROAM is an offline Python toolkit developed as part of
the access point evaluation for AMPRnet Sweden.

It generates configuration previews for OpenWrt, maintains
a hardware evaluation database and provides benchmark
analysis and battery runtime calculations.

## Revised requirements

Following technical feedback received on 17 December 2026,
the intended AP architecture now uses:

- One SSID named amproam.
- WPA2-Enterprise with EAP-TLS.
- Primary and secondary RADIUS authentication servers.
- UDP port 1812 without RADIUS accounting.
- One shared secret per access point.
- Static assigned upstream IPv4 addressing.
- Private IPv4 addressing and DHCP for wireless clients.
- Local firewall enforcement and NAT.
- Isolation from upstream local networks.
- CLI/SSH-compatible configuration fragments.

The existing Raspberry Pi 3 Model B deployment is the
reported reference architecture. OpenWrt One is the
primary candidate for laboratory validation in January.

## Installation

Python 3.14 was used for Windows development.

    python -m venv .venv

On Windows:

    .\.venv\Scripts\Activate.ps1

On Linux:

    source .venv/bin/activate

Install and verify dependencies:

    python -m pip install -r requirements.txt
    python -m pip check
    python -m pytest -q

## Usage

    python main.py --version
    python main.py status
    python main.py hardware
    python main.py hardware --device openwrt-one
    python main.py validate
    python main.py generate --radio radio0 --uplink eth1
    python main.py benchmark

Battery runtime example:

    python main.py power --voltage 12 --capacity 250 --watts 20

## Generated configuration

Each CLI package is written into a separate directory
under configs/.

- wireless.uci: enterprise Wi-Fi and candidate dual RADIUS.
- network.uci: static upstream and private client network.
- dhcp.uci: client address allocation.
- firewall.uci: local firewall4 configuration and NAT.
- firewall.json: descriptive firewall policy.
- manifest.json: limitations and deployment status.

All generated packages are offline laboratory previews.

## Project structure

- radius.py: RADIUS input validation.
- topology.py: routed network validation.
- routed.py: network, DHCP and firewall generation.
- validator.py: integrated configuration validation.
- generator.py: wireless configuration generation.
- network.py: network generator interface.
- firewall.py: firewall policy and UCI interface.
- hardware.py: hardware database and evaluation criteria.
- benchmark.py: benchmark analysis.
- power.py: battery runtime and energy calculations.
- main.py: command-line interface.
- data/: hardware, configuration and benchmark inputs.
- templates/: wireless configuration template.
- tests/: automated regression tests.

## Verification status

Windows Python 3.14.0:
252 automated tests passed on 18 December 2026.

The v0.1.0 baseline previously passed 161 tests on
Windows and Linux.

Linux verification using a dedicated Ubuntu 24.04 WSL2
environment with Python 3.12.3:

252 automated tests passed in 4.34 seconds.

pip check reported no broken requirements on either platform.
pip-audit 2.10.1 reported no known vulnerabilities in the
pinned requirements on 18 December 2026.

Dependencies use exact version pins but are not hash-locked.
No physical hardware tests have been performed.

## Security and deployment limitations

The toolkit does not connect to access points or deploy
configurations automatically.

Wireless interfaces are disabled in generated previews.

All example RADIUS addresses and DNS resolver addresses
are placeholders. Real secrets must remain outside source
files, logs, documentation and shared release archives.

RADIUS failover, the candidate hostapd BSS options and
source-address binding must be verified on actual firmware.

EAP-TLS must be enforced by RADIUS server policy.
Clients must independently verify the trusted CA and
expected server certificate identity.

The firewall configuration requires firewall4 compilation,
existing-rule review and physical isolation testing.

Management access, country settings, actual hardware port
mapping and production network assignments require review.

The initial client forwarding design is IPv4-only.
IPv6 behaviour must be tested before deployment.

Never overwrite live OpenWrt configuration files with
generated previews.

See LAB-TEST-PLAN.md, CHANGELOG.md and AUDIT.md.
