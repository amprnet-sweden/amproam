# Source audit — 14 December 2026

Scope: supplied Windows ZIP, eight Python modules, two templates, eight original test modules and three data files. No device or production system accessed. Original suite independently passed: 145 tests. Revised suite independently passed: 161 tests (16 additional cases), Linux Python 3.13.5 / Pydantic 2.13.5 / Jinja2 3.1.6 / pytest 9.0.2.

## Changes

* Reject scoped IPv6 and unsuitable RADIUS addresses; normalize and quote accepted addresses. Revalidate network models at generation boundaries to detect post-validation mutations.
* Reject uplink names that collide with generated VLAN devices or bridges.
* Reject duplicate benchmark headers and malformed supplied firmware SHA-256 values; avoid integer-to-float overflow in count validation and reject nonfinite energy efficiency.
* Revalidate power inputs and reject nonfinite calculated totals and costs.
* Stage CLI configuration packages before publishing, clean failed staging writes and preserve earlier packages on repeat generation. Concurrent writers and crash durability are not certified; standalone module exports still overwrite their individual preview files.
* Keep benchmark CLI output valid JSON even with zero measurements; reject invalid platform filters and conflicting hardware selectors.
* Suppress raw Pydantic input values in CLI validation errors; this is not comprehensive secret sanitization (field locations and other errors can still contain user-controlled text).
* Expand ignore rules, add documentation, remove caches from distributed archive.

## Outstanding

No UCI parser or hardware interoperability tests were run. The wireless and network outputs are fragments, country is not applied, secrets remain placeholders, management network is not generated, gateway firewall enforcement is unspecified, and actual physical mappings are unknown. Benchmark grouping does not prove equivalent observation windows, actual RF conditions or data provenance; isolation columns are not automatically evaluated. Battery estimates are not electrical sizing advice. Hardware facts, current firmware and dependencies were not independently reverified against upstream sources in this source-only audit. No dependency vulnerability scan was performed. Original exact dependency pins retained. RouterOS, Ansible, and production deployment are out of scope for this checkpoint.

## Final verification - 16 December 2026

Tested the updated version on Windows using Python 3.14 and a clean virtual environment.

- Automated tests: 161 passed in 6.84s.

- Failed tests: 0.

- Dependency check: no broken requirements.

- Python compilation: passed.

- All six CLI commands tested.

- All four generated configuration files reviewed.

- Hardware database: 11 entries.

- Recorded physical benchmarks: 0.

The software tests are now complete on both Windows and Linux. No further code changes were needed after the Windows tests.

Physical hardware testing and dependency vulnerability scanning are still pending. The generated configurations are lab previews and arent ready for production use.



## Version 0.2.0 release audit - 18 December 2026

### Scope

Revised Python source, configuration generators,
hardware database and tests following AMPRnet feedback.

### Software verification

Windows:
- Python 3.14.0.
- 252 automated tests passed in 6.58 seconds.
- Dependency consistency check passed.
- Configuration validation and generation passed.

Linux:
- Dedicated Ubuntu 24.04 WSL2 distribution.
- Python 3.12.3.
- Clean project-specific virtual environment.
- 252 automated tests passed in 4.34 seconds.
- Dependency consistency and compilation checks passed.
- Configuration validation and generation passed.

### Dependency vulnerability audit

pip-audit 2.10.1 was installed in a separate
virtual environment and executed against requirements.txt.

No known vulnerabilities were reported.

The audit checks published dependency vulnerabilities.
It does not prove that dependencies are free of unknown
vulnerabilities. Exact dependency version pins are retained;
artifact hash-locking remains a future reproducibility task.

### Configuration security review

- Single enterprise SSID.
- Accounting removed.
- Dual RADIUS candidate configuration.
- Validated static upstream and private network settings.
- DHCP pool validation.
- Local firewall and NAT generation.
- Protected destination filtering.
- Explicit IPv6 forwarding restrictions.
- Disabled wireless interface in generated previews.
- Secret references only.

### Outstanding physical validation

No physical benchmarks or production deployment tests
were performed.

RADIUS failover, source-address binding, EAP-TLS policy,
firewall4 rule compilation, hardware interfaces and recovery
procedures require laboratory verification.

Performance thresholds remain subject to group agreement.

Release classification: offline laboratory preview.
Deployment approval: pending.
