# AMPROAM - Laboratory Validation Plan

Target: January 2027

## Objective

Evaluate OpenWrt One against the reported Raspberry Pi
3 Model B reference architecture, using the previously
accepted AMPROAM measurement methodology.

All initial testing must take place in an isolated,
authorized laboratory environment.

## Phase 1 - Preparation

- Record exact hardware revision and firmware version.
- Record firmware image SHA-256.
- Verify installed enterprise-capable wireless packages.
- Confirm radio and Ethernet port mappings.
- Establish management access and recovery procedure.
- Back up original device configuration.
- Prepare two laboratory FreeRADIUS servers.
- Create laboratory CA, server and client certificates.
- Confirm DNS, upstream routing and protected networks.

Never use production credentials in the lab.

## Phase 2 - Configuration validation

- Review generated wireless, network, DHCP and firewall files.
- Confirm a single SSID named amproam.
- Confirm absence of guest SSIDs and accounting settings.
- Verify actual generated hostapd configuration.
- Verify the primary and secondary server ordering.
- Verify that RADIUS traffic uses the assigned AP source IP.
- Resolve secret references securely outside the source tree.
- Validate UCI configuration before application.
- Compile and inspect firewall4 rules.
- Confirm protected-destination rules precede forwarding.
- Check existing firewall zones and management interfaces.
- Verify country and regulatory settings.

Enable the wireless interface only after review.

## Phase 3 - Authentication and certificates

- Connect using a valid client certificate and trusted CA.
- Verify the expected server identity on the client.
- Reject untrusted and expired certificates.
- Reject incorrect server identities.
- Reject authentication without a valid client certificate.
- Reject PEAP and password authentication.
- Test certificate revocation according to agreed policy.
- Verify that RADIUS accounting is absent.
- Record authentication success rate and latency.

## Phase 4 - RADIUS redundancy

- Test authentication against the primary server.
- Introduce a controlled primary server outage.
- Verify authentication through the secondary server.
- Measure failover time and authentication interruptions.
- Restore the primary server and observe recovery behaviour.
- Ensure explicit authentication rejection is not bypassed.
- Simulate both servers being unavailable.
- Confirm authentication fails closed.

## Phase 5 - Network security

- Verify clients receive private IPv4 addresses.
- Verify DHCP does not run on the upstream interface.
- Verify DNS resolution and permitted IPv4 connectivity.
- Verify NAT uses the assigned upstream AP address.
- Verify clients cannot access protected upstream networks.
- Verify clients cannot directly access RADIUS servers.
- Test isolation between wireless clients.
- Verify AP administrative services are inaccessible
  from the wireless client network.
- Verify IPv6 does not bypass the intended routing policy.
- Verify unexpected inbound upstream traffic is rejected.
- Confirm only explicitly permitted services are reachable.

Document all expected and observed results separately.

## Phase 6 - Performance and energy

Reuse the previously accepted benchmark methodology.

- Test agreed simultaneous client counts.
- Measure aggregate TCP throughput with iperf3.
- Measure per-client throughput distribution.
- Measure latency, UDP jitter and packet loss.
- Record CPU and memory utilisation.
- Record average and peak input power.
- Use matching measurement boundaries and time windows.
- Compare equivalent radio settings and client loads.
- Repeat comparable tests and retain raw logs.

Record results using data/benchmarks.csv.

Do not publish estimated results as measurements.

## Phase 7 - Reliability and recovery

- Test controlled power interruption.
- Test uplink interruption and restoration.
- Test device reboot and configuration persistence.
- Verify recovery after a failed configuration change.
- Verify the backup and rollback procedure.
- Record recovery times and unexpected behaviour.

## Acceptance criteria

Numerical thresholds remain to be agreed by the group:

- Authentication success rate.
- Authentication latency.
- RADIUS failover time.
- Simultaneous client capacity.
- Throughput and latency.
- Power consumption.
- Recovery time.

Security-critical failures must be resolved and retested
before considering production access point registration.

## Production integration

After successful lab results and explicit team approval:

- Apply for test access point status.
- Obtain authorized production network assignments.
- Confirm production server and certificate requirements.
- Conduct controlled integration testing.
- Record findings and obtain deployment approval.

The Python test suite alone does not establish physical
compatibility or readiness for production.
