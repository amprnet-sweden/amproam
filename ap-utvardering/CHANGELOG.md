# Changelog

## 0.2.0 - 18 December 2026

### Added

- Strict dual RADIUS configuration validation.
- EAP-TLS policy and server identity requirements.
- Candidate hostapd secondary RADIUS settings.
- Candidate static RADIUS source-address binding.
- Static upstream IPv4 topology configuration.
- RFC1918 client network and validated DHCP pool.
- DNS resolver configuration.
- Local OpenWrt firewall4 and NAT generation.
- Protected destination filtering.
- Explicit IPv4-only client forwarding policy.
- Revised hardware evaluation criteria.

### Changed

- Wireless configuration restricted to amproam.
- Existing Raspberry Pi 3 Model B reference documented.
- OpenWrt One selected as the primary lab candidate.
- Hardware database schema updated from 2 to 3.
- CLI configuration packages expanded to six files.

### Removed

- Open guest network generation.
- RADIUS accounting settings.
- Legacy VLAN-based configuration generation.
- Upstream firewall enforcement assumption.

### Verification

- Original baseline: 161 automated tests.
- Revised Windows development suite: 252 passing tests.
- Physical benchmark measurements: none.
- Linux regression testing: 252 passing tests.
- Pinned dependency audit: no known vulnerabilities reported.
- Dependency consistency checks: passed on both platforms.
- Physical deployment approval: pending.

## 0.1.0 - 16 December 2026

Initial hardware evaluation and offline configuration
prototype with benchmark and power-analysis tools.

161 automated tests passed on Windows and Linux.
