from generator import OUTPUT_DIR
from validator import NetworkConfig, validate_device
from routed import generate_routed_network


def generate_network(
    config: NetworkConfig,
    uplink: str,
) -> str:
    validate_device(config)

    return generate_routed_network(
        config.topology,
        uplink,
    )


def export_network(config: NetworkConfig, uplink: str):
    content = generate_network(config, uplink)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    path = OUTPUT_DIR / (
        f"{config.device_id}-network.uci"
    )

    path.write_text(content, encoding="utf-8")
    return path
