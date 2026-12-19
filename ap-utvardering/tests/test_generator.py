
from pathlib import Path

import pytest

from generator import generate_openwrt, uci_quote
from validator import NetworkConfig


BASE_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture
def lab_config():
    path = BASE_DIR / "data" / "lab-network.json"

    return NetworkConfig.model_validate_json(
        path.read_text(encoding="utf-8-sig")
    )


def test_generate_configuration(lab_config):
    output = generate_openwrt(lab_config)

    assert isinstance(output, str)
    assert len(output) > 0


def test_single_ssid(lab_config):
    output = generate_openwrt(lab_config)

    assert output.count("config wifi-iface") == 1
    assert "option ssid 'amproam'" in output
    assert "GUEST" not in output


def test_enterprise_encryption(lab_config):
    output = generate_openwrt(lab_config)

    assert "option encryption 'wpa2+ccmp'" in output


def test_guest_network(lab_config):
    output = generate_openwrt(lab_config)

    assert "option encryption 'none'" not in output


def test_radius_configuration(lab_config):
    output = generate_openwrt(lab_config)

    assert "option auth_server '192.0.2.10'" in output
    assert "option auth_port '1812'" in output
    assert "list hostapd_bss_options 'auth_server_addr=192.0.2.11'" in output
    assert "list hostapd_bss_options 'auth_server_port=1812'" in output
    assert "acct_" not in output
    assert "1813" not in output
    assert output.index("192.0.2.10") < output.index("192.0.2.11")


def test_secret_reference(lab_config):
    output = generate_openwrt(lab_config)

    assert "option auth_secret '$AMPROAM_RADIUS_SECRET'" in output
    assert "list hostapd_bss_options 'auth_server_shared_secret=$AMPROAM_RADIUS_SECRET'" in output


def test_separate_networks(lab_config):
    output = generate_openwrt(lab_config)

    assert "option network 'amproam'" in output
    assert "option network 'amproam_vlan20'" not in output


def test_client_isolation(lab_config):
    output = generate_openwrt(lab_config)

    assert output.count("option isolate '1'") == 1


def test_interfaces_disabled(lab_config):
    output = generate_openwrt(lab_config)

    assert output.count("option disabled '1'") == 1


def test_invalid_radio(lab_config):
    with pytest.raises(ValueError):
        generate_openwrt(lab_config, radio="invalid")


def test_deterministic_generation(lab_config):
    first = generate_openwrt(lab_config)
    second = generate_openwrt(lab_config)

    assert first == second


def test_uci_quote():
    assert uci_quote("AMPROAM") == "'AMPROAM'"
    assert uci_quote("test'network") == "'test'\\''network'"


def test_invalid_uci_string():
    with pytest.raises(ValueError):
        uci_quote("invalid\nnetwork")


def test_unsupported_platform(lab_config):
    data = lab_config.model_dump()
    data["device_id"] = "cap-ax"

    config = NetworkConfig.model_validate(data)

    with pytest.raises(ValueError):
        generate_openwrt(config)


def test_radius_source_binding(lab_config):
    output = generate_openwrt(lab_config)

    assert (
        "list hostapd_bss_options "
        "'radius_client_addr=192.0.2.2'"
    ) in output
