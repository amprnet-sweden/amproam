
from pathlib import Path

import pytest

from network import generate_network
from generator import generate_openwrt
from validator import NetworkConfig


BASE_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture
def lab_config():
    path = BASE_DIR / "data" / "lab-network.json"

    return NetworkConfig.model_validate_json(
        path.read_text(encoding="utf-8-sig")
    )


def test_generate_network(lab_config):
    output = generate_network(lab_config, "eth1")

    assert isinstance(output, str)
    assert len(output) > 0


def test_vlan_devices(lab_config):
    output = generate_network(lab_config, "eth1")

    assert "option name 'apv10'" not in output
    assert "option name 'apv20'" not in output
    assert output.count("option type '8021q'") == 0


def test_vlan_ids(lab_config):
    output = generate_network(lab_config, "eth1")

    assert "option vid '10'" not in output
    assert "option vid '20'" not in output


def test_bridges(lab_config):
    output = generate_network(lab_config, "eth1")

    assert "option name 'br-amproam'" in output
    assert "option name 'br-ap20'" not in output
    assert output.count("option type 'bridge'") == 1


def test_bridge_ports(lab_config):
    output = generate_network(lab_config, "eth1")

    assert "list ports" not in output
    assert "list ports 'apv20'" not in output


def test_uplink(lab_config):
    output = generate_network(lab_config, "eth1")

    assert output.count("option device 'eth1'") == 1


def test_alternative_uplink(lab_config):
    output = generate_network(lab_config, "eth0")

    assert output.count("option device 'eth0'") == 1


@pytest.mark.parametrize(
    "uplink",
    ["", "eth1; reboot", "eth 1", "eth1\n", "a" * 16]
)
def test_invalid_uplink(lab_config, uplink):
    with pytest.raises(ValueError):
        generate_network(lab_config, uplink)


def test_static_ip_configuration(lab_config):
    output = generate_network(lab_config, "eth1")

    assert output.count("option proto 'static'") == 2
    assert "option ipaddr '192.0.2.2'" in output
    assert "option ipaddr '10.77.0.1'" in output


def test_management_vlan_reserved(lab_config):
    output = generate_network(lab_config, "eth1")

    assert "option vid '99'" not in output
    assert "amproam_vlan99" not in output


def test_wireless_network_consistency(lab_config):
    wireless = generate_openwrt(lab_config)
    network = generate_network(lab_config, "eth1")

    for ssid in lab_config.ssids:
        interface = "amproam"

        assert f"option network '{interface}'" in wireless
        assert f"config interface '{interface}'" in network


def test_deterministic_network_generation(lab_config):
    first = generate_network(lab_config, "eth1")
    second = generate_network(lab_config, "eth1")

    assert first == second


def test_unsupported_platform(lab_config):
    data = lab_config.model_dump()
    data["device_id"] = "cap-ax"

    config = NetworkConfig.model_validate(data)

    with pytest.raises(ValueError):
        generate_network(config, "eth1")
