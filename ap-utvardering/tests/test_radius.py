import pytest
from pydantic import ValidationError

from radius import RadiusConfig


@pytest.fixture
def config():
    return {
        "primary": "192.0.2.10",
        "secondary": "192.0.2.11",
        "secret_reference": "AMPROAM_RADIUS_SECRET",
    }


def test_valid_radius(config):
    result = RadiusConfig.model_validate(config)

    assert result.primary == "192.0.2.10"
    assert result.secondary == "192.0.2.11"
    assert result.authentication_port == 1812
    assert result.eap_method == "EAP-TLS"


def test_duplicate_servers(config):
    config["secondary"] = config["primary"]

    with pytest.raises(ValidationError):
        RadiusConfig.model_validate(config)


@pytest.mark.parametrize("address", [
    "999.0.0.1",
    "127.0.0.1",
    "0.0.0.0",
    "224.0.0.1",
    "169.254.1.1",
    "255.255.255.255",
    "::1",
    "192.0.2.10\ninvalid",
])
@pytest.mark.parametrize("field", [
    "primary",
    "secondary",
])
def test_invalid_addresses(config, address, field):
    config[field] = address

    with pytest.raises(ValidationError):
        RadiusConfig.model_validate(config)


@pytest.mark.parametrize("port", [
    1813, 0, 65536, "1812"
])
def test_invalid_port(config, port):
    config["authentication_port"] = port

    with pytest.raises(ValidationError):
        RadiusConfig.model_validate(config)


@pytest.mark.parametrize("method", [
    "PEAP",
    "EAP-TTLS",
    "password",
])
def test_invalid_eap(config, method):
    config["eap_method"] = method

    with pytest.raises(ValidationError):
        RadiusConfig.model_validate(config)


def test_accounting_rejected(config):
    config["accounting_port"] = 1813

    with pytest.raises(ValidationError):
        RadiusConfig.model_validate(config)


def test_invalid_certificate_name(config):
    config["expected_server_name"] = "example.com"

    with pytest.raises(ValidationError):
        RadiusConfig.model_validate(config)


def test_invalid_secret_reference(config):
    config["secret_reference"] = "actual secret value"

    with pytest.raises(ValidationError):
        RadiusConfig.model_validate(config)


def test_missing_secondary(config):
    del config["secondary"]

    with pytest.raises(ValidationError):
        RadiusConfig.model_validate(config)
