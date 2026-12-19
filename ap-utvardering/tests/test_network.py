
import json
from pathlib import Path

import pytest
from pydantic import ValidationError

from validator import NetworkConfig, validate_device


BASE_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture
def network():
    path = BASE_DIR / "data" / "lab-network.json"
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )


def test_valid_network(network):
    config = NetworkConfig.model_validate(network)
    assert len(config.ssids) == 1


def test_duplicate_ssid(network):
    network["ssids"].append(
        dict(network["ssids"][0])
    )

    with pytest.raises(ValidationError):
        NetworkConfig.model_validate(network)


def test_second_ssid_with_different_name(network):
    second = dict(network["ssids"][0])
    second["name"] = "unauthorized-network"
    network["ssids"].append(second)

    with pytest.raises(ValidationError):
        NetworkConfig.model_validate(network)


def test_legacy_management_vlan_rejected(network):
    network["management_vlan"] = 10

    with pytest.raises(ValidationError):
        NetworkConfig.model_validate(network)


def test_legacy_vlan_field_rejected(network):
    network["ssids"][0]["vlan_id"] = 10

    with pytest.raises(ValidationError):
        NetworkConfig.model_validate(network)


def test_missing_radius(network):
    network["ssids"][0]["radius"] = None

    with pytest.raises(ValidationError):
        NetworkConfig.model_validate(network)


def test_invalid_radius_address(network):
    network["ssids"][0]["radius"]["primary"] = (
        "999.0.0.1"
    )

    with pytest.raises(ValidationError):
        NetworkConfig.model_validate(network)


def test_invalid_radius_port(network):
    network["ssids"][0]["radius"][
        "authentication_port"
    ] = 65536

    with pytest.raises(ValidationError):
        NetworkConfig.model_validate(network)


def test_client_isolation_required(network):
    network["ssids"][0]["client_isolation"] = False

    with pytest.raises(ValidationError):
        NetworkConfig.model_validate(network)


def test_invalid_ssid_length(network):
    network["ssids"][0]["name"] = "A" * 33

    with pytest.raises(ValidationError):
        NetworkConfig.model_validate(network)


def test_multibyte_ssid_length(network):
    network["ssids"][0]["name"] = "å" * 17

    with pytest.raises(ValidationError):
        NetworkConfig.model_validate(network)


def test_single_ssid(network):
    config = NetworkConfig.model_validate(network)
    assert len(config.ssids) == 1
    assert config.ssids[0].name == "amproam"


def test_unknown_device(network):
    network["device_id"] = "unknown-device"
    config = NetworkConfig.model_validate(network)

    with pytest.raises(KeyError):
        validate_device(config)


def test_no_enterprise_network(network):
    network["ssids"][0]["security"] = "open"
    network["ssids"][0]["radius"] = None

    with pytest.raises(ValidationError):
        NetworkConfig.model_validate(network)


def test_invalid_secret_reference(network):
    network["ssids"][0]["radius"][
        "secret_reference"
    ] = "invalid secret"

    with pytest.raises(ValidationError):
        NetworkConfig.model_validate(network)


def test_radius_on_open_network(network):
    network["ssids"][0]["security"] = "open"

    with pytest.raises(ValidationError):
        NetworkConfig.model_validate(network)
