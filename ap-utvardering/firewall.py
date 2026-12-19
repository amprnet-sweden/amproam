import json
from pathlib import Path

from generator import OUTPUT_DIR
from validator import NetworkConfig, validate_device
from routed import generate_routed_firewall


def generate_firewall_uci(config: NetworkConfig) -> str:
    validate_device(config)

    return generate_routed_firewall(
        config.topology,
        config.ssids[0].radius,
    )


def generate_firewall_policy(config: NetworkConfig) -> dict:
    validate_device(config)

    radius = config.ssids[0].radius

    blocked = sorted({
        *config.topology.blocked_destinations(),
        f"{radius.primary}/32",
        f"{radius.secondary}/32",
    })

    return {
        "schema_version": 2,
        "device_id": config.device_id,
        "mode": "lab-preview",
        "enforcement_location": "access-point",
        "address_families": ["ipv4", "ipv6"],
        "default_interzone_policy": "deny",
        "client_input_policy": "reject",
        "ipv6_forwarding": False,
        "nat": True,
        "zones": [
            {
                "name": "amproam",
                "role": "wireless-clients",
            },
            {
                "name": "upstream",
                "role": "external-network",
            },
        ],
        "rules": [
            {
                "source": "amproam",
                "destination": "ap-dhcp",
                "action": "allow",
            },
            {
                "source": "amproam",
                "destination": "ap-dns",
                "action": "allow",
            },
            {
                "source": "amproam",
                "destination": "protected-networks",
                "action": "deny",
            },
            {
                "source": "amproam",
                "destination": "upstream-ipv6",
                "action": "deny",
            },
            {
                "source": "amproam",
                "destination": "permitted-upstream-ipv4",
                "action": "allow",
            },
        ],
        "protected_destinations": blocked,
        "deployment_ready": False,
    }


def export_firewall_policy(config: NetworkConfig) -> Path:
    policy = generate_firewall_policy(config)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    path = OUTPUT_DIR / (
        f"{config.device_id}-firewall.json"
    )

    path.write_text(
        json.dumps(policy, indent=4),
        encoding="utf-8",
    )

    return path
