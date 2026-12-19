import pytest
from pydantic import ValidationError

from topology import TopologyConfig


@pytest.fixture
def config():
    return {
        "profile": "lab",
        "uplink_cidr": "192.0.2.2/24",
        "upstream_gateway": "192.0.2.1",
        "client_gateway_cidr": "10.77.0.1/24",
        "protected_networks": ["198.51.100.0/24"],
    }


def test_valid_topology(config):
    result = TopologyConfig.model_validate(config)

    assert result.dhcp_start == 100
    assert result.dhcp_limit == 100


def test_amprnet_profile(config):
    config.update({
        "profile": "amprnet",
        "uplink_cidr": "44.1.2.3/24",
        "upstream_gateway": "44.1.2.1",
    })

    result = TopologyConfig.model_validate(config)
    assert result.profile == "amprnet"


@pytest.mark.parametrize("changes", [
    {"profile": "amprnet"},
    {"uplink_cidr": "127.0.0.2/24"},
    {"uplink_cidr": "192.0.2.2/32"},
    {"uplink_cidr": "192.0.2.2"},
    {"uplink_cidr": "192.0.2.0/24"},
    {"upstream_gateway": "192.0.2.255"},
    {"upstream_gateway": "192.0.2.2"},
    {"upstream_gateway": "198.51.100.1"},
    {"client_gateway_cidr": "8.8.8.1/24"},
    {"client_gateway_cidr": "10.77.0.0/24"},
    {"client_gateway_cidr": "10.77.0.255/24"},
    {"dhcp_limit": 156},
    {"client_gateway_cidr": "10.77.0.100/24"},
    {"dhcp_start": 0},
    {"dhcp_limit": 0},
    {"protected_networks": ["0.0.0.0/0"]},
    {"protected_networks": ["invalid"]},
])
def test_invalid_topology(config, changes):
    config.update(changes)

    with pytest.raises(ValidationError):
        TopologyConfig.model_validate(config)


def test_overlapping_networks(config):
    config.update({
        "uplink_cidr": "10.77.0.2/24",
        "upstream_gateway": "10.77.0.254",
    })

    with pytest.raises(ValidationError):
        TopologyConfig.model_validate(config)


def test_upstream_is_blocked(config):
    result = TopologyConfig.model_validate(config)
    assert "192.0.2.0/24" in result.blocked_destinations()


def test_additional_protected_network(config):
    result = TopologyConfig.model_validate(config)
    assert "198.51.100.0/24" in result.blocked_destinations()


def test_private_networks_blocked(config):
    result = TopologyConfig.model_validate(config)

    assert {
        "10.0.0.0/8",
        "172.16.0.0/12",
        "192.168.0.0/16",
    }.issubset(result.blocked_destinations())


def test_unknown_fields_rejected(config):
    config["vlan_id"] = 10

    with pytest.raises(ValidationError):
        TopologyConfig.model_validate(config)


def test_maximum_valid_dhcp_pool(config):
    config["dhcp_limit"] = 155
    result = TopologyConfig.model_validate(config)
    assert result.dhcp_limit == 155


@pytest.mark.parametrize("servers", [
    ["invalid"],
    ["127.0.0.1"],
    ["224.0.0.1"],
    ["10.77.0.1"],
    ["192.0.2.2"],
    ["192.0.2.53", "192.0.2.53"],
])
def test_invalid_dns_servers(config, servers):
    config["dns_servers"] = servers

    with pytest.raises(ValidationError):
        TopologyConfig.model_validate(config)


def test_valid_dns_servers(config):
    config["dns_servers"] = ["192.0.2.53"]
    result = TopologyConfig.model_validate(config)

    assert result.dns_servers == ["192.0.2.53"]


def test_default_uplink_subnet_rejected(config):
    config["uplink_cidr"] = "192.0.2.2/0"

    with pytest.raises(ValidationError):
        TopologyConfig.model_validate(config)
