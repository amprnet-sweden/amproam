
from pathlib import Path

import pytest

from firewall import generate_firewall_policy
from validator import NetworkConfig


BASE_DIR = Path(__file__).resolve().parents[1]


@pytest.fixture
def lab_config():
    path = BASE_DIR / "data" / "lab-network.json"

    return NetworkConfig.model_validate_json(
        path.read_text(encoding="utf-8-sig")
    )


def test_policy_generation(lab_config):
    policy = generate_firewall_policy(lab_config)

    assert isinstance(policy, dict)
    assert policy["schema_version"] == 2


def test_zone_count(lab_config):
    policy = generate_firewall_policy(lab_config)

    assert len(policy["zones"]) == 2


def test_rule_count(lab_config):
    policy = generate_firewall_policy(lab_config)

    assert len(policy["rules"]) == 5


def test_default_deny(lab_config):
    policy = generate_firewall_policy(lab_config)

    assert policy["default_interzone_policy"] == "deny"


def test_management_protection(lab_config):
    policy = generate_firewall_policy(lab_config)
    assert policy["client_input_policy"] == "reject"
    assert policy["ipv6_forwarding"] is False
    assert policy["nat"] is True


def test_no_guest_zone(lab_config):
    policy = generate_firewall_policy(lab_config)
    names = {zone["name"] for zone in policy["zones"]}
    assert names == {"amproam", "upstream"}


def test_address_families(lab_config):
    policy = generate_firewall_policy(lab_config)

    assert set(policy["address_families"]) == {
        "ipv4", "ipv6"
    }


def test_local_enforcement(lab_config):
    policy = generate_firewall_policy(lab_config)

    assert policy["enforcement_location"] == (
        "access-point"
    )


def test_deployment_disabled(lab_config):
    policy = generate_firewall_policy(lab_config)

    assert policy["deployment_ready"] is False
    assert policy["mode"] == "lab-preview"


def test_unique_rules(lab_config):
    policy = generate_firewall_policy(lab_config)

    rules = [
        (
            rule["source"],
            rule["destination"],
            rule["action"],
        )
        for rule in policy["rules"]
    ]

    assert len(rules) == len(set(rules))


def test_deterministic_policy(lab_config):
    first = generate_firewall_policy(lab_config)
    second = generate_firewall_policy(lab_config)

    assert first == second


def test_unsupported_platform(lab_config):
    data = lab_config.model_dump()
    data["device_id"] = "cap-ax"

    config = NetworkConfig.model_validate(data)

    with pytest.raises(ValueError):
        generate_firewall_policy(config)
