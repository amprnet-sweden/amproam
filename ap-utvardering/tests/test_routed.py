import pytest
from pydantic import ValidationError

from radius import RadiusConfig
from topology import TopologyConfig
from routed import (
    generate_routed_network,
    generate_dhcp,
    generate_routed_firewall,
)


@pytest.fixture
def topology():
    return TopologyConfig(
        uplink_cidr="192.0.2.2/24",
        upstream_gateway="192.0.2.1",
        client_gateway_cidr="10.77.0.1/24",
        protected_networks=["198.51.100.0/24"],
    )


@pytest.fixture
def radius():
    return RadiusConfig(
        primary="192.0.2.10",
        secondary="192.0.2.11",
        secret_reference="AMPROAM_RADIUS_SECRET",
    )


def test_static_network(topology):
    result = generate_routed_network(topology, "eth1")

    assert "option proto 'static'" in result
    assert "option ipaddr '192.0.2.2'" in result
    assert "option gateway '192.0.2.1'" in result
    assert "option ipaddr '10.77.0.1'" in result


def test_no_vlan(topology):
    result = generate_routed_network(topology, "eth1")

    assert "8021q" not in result
    assert "option vid" not in result
    assert "list ports" not in result


def test_interface_separation(topology):
    result = generate_routed_network(topology, "eth1")

    assert "config interface 'amproam_up'" in result
    assert "config interface 'amproam'" in result
    assert "option device 'br-amproam'" in result


@pytest.mark.parametrize("uplink", [
    "",
    "eth1; reboot",
    "eth1\n",
    "br-amproam",
    "amproam",
    "amproam_up",
    "lo",
])
def test_invalid_uplink(topology, uplink):
    with pytest.raises(ValueError):
        generate_routed_network(topology, uplink)


def test_dhcp_pool(topology):
    result = generate_dhcp(topology)

    assert "option start '100'" in result
    assert "option limit '100'" in result
    assert "option leasetime '12h'" in result


def test_no_upstream_dhcp(topology):
    result = generate_dhcp(topology)
    upstream = result.split("config dhcp 'amproam_up'")[1]

    assert "option ignore '1'" in upstream


def test_no_ipv6_advertisements(topology):
    result = generate_dhcp(topology)

    assert "option dhcpv6 'server'" not in result
    assert "option ra 'server'" not in result
    assert "option ndp 'disabled'" in result


def test_local_nat(topology, radius):
    result = generate_routed_firewall(topology, radius)

    assert "option masq '1'" in result
    assert "option masq6 '0'" in result
    assert "list masq_src '10.77.0.0/24'" in result


def test_default_deny(topology, radius):
    result = generate_routed_firewall(topology, radius)

    assert result.count("option forward 'REJECT'") == 3
    assert result.count("option input 'REJECT'") == 3
    assert "config forwarding" not in result


def test_protected_networks(topology, radius):
    result = generate_routed_firewall(topology, radius)

    assert "list dest_ip '192.0.2.0/24'" in result
    assert "list dest_ip '198.51.100.0/24'" in result
    assert "list dest_ip '10.0.0.0/8'" in result


def test_radius_servers_protected(topology, radius):
    result = generate_routed_firewall(topology, radius)

    assert "list dest_ip '192.0.2.10/32'" in result
    assert "list dest_ip '192.0.2.11/32'" in result


def test_block_before_allow(topology, radius):
    result = generate_routed_firewall(topology, radius)

    assert result.index("config rule 'block_protected'") < (
        result.index("config rule 'allow_client_ipv4'")
    )


def test_ipv6_forwarding_blocked(topology, radius):
    result = generate_routed_firewall(topology, radius)

    rule = result.split(
        "config rule 'block_ipv6_forwarding'"
    )[1].split("config rule")[0]

    assert "option family 'ipv6'" in rule
    assert "option target 'REJECT'" in rule


def test_mutated_topology_rejected(topology):
    topology.dhcp_limit = 9999

    with pytest.raises(ValidationError):
        generate_dhcp(topology)


def test_no_secrets_in_firewall(topology, radius):
    result = generate_routed_firewall(topology, radius)

    assert radius.secret_reference not in result


def test_deterministic_generation(topology, radius):
    assert (
        generate_routed_firewall(topology, radius)
        == generate_routed_firewall(topology, radius)
    )


def test_dns_generation(topology):
    topology.dns_servers = ["192.0.2.53"]
    result = generate_routed_network(topology, "eth1")

    assert "list dns '192.0.2.53'" in result
    assert "option peerdns '0'" in result


def test_dns_restricted_to_ap(topology, radius):
    result = generate_routed_firewall(topology, radius)

    section = result.split(
        "config rule 'allow_client_dns'"
    )[1].split("config rule")[0]

    assert "list src_ip '10.77.0.0/24'" in section
    assert "list dest_ip '10.77.0.1'" in section
