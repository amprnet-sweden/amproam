
import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from hardware import load_database
from validator import NetworkConfig, validate_device


BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = BASE_DIR / "templates"
OUTPUT_DIR = BASE_DIR / "configs"


def uci_quote(value: str) -> str:
    if any(ord(char) < 32 or ord(char) == 127
           for char in value):
        raise ValueError("Invalid UCI string")

    return "'" + value.replace("'", "'\\''") + "'"


def create_environment() -> Environment:
    environment = Environment(
        loader=FileSystemLoader(TEMPLATE_DIR),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
        autoescape=False,
    )

    environment.filters["uci_quote"] = uci_quote

    return environment


def generate_openwrt(
    config: NetworkConfig,
    radio: str = "radio0",
) -> str:

    validate_device(config, load_database())

    if not re.fullmatch(r"radio[0-9]+", radio):
        raise ValueError("Invalid radio identifier")

    environment = create_environment()
    template = environment.get_template("openwrt.j2")

    return template.render(
        **config.model_dump(),
        radio=radio,
    )


def export_configuration(
    content: str,
    device_id: str,
) -> Path:

    if not re.fullmatch(r"[a-z0-9-]+", device_id):
        raise ValueError("Invalid device ID")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = (
        OUTPUT_DIR / f"{device_id}-wireless.uci"
    )

    output_path.write_text(
        content,
        encoding="utf-8",
    )

    return output_path


if __name__ == "__main__":
    input_path = BASE_DIR / "data" / "lab-network.json"

    config = NetworkConfig.model_validate_json(
        input_path.read_text(encoding="utf-8-sig")
    )

    content = generate_openwrt(config)
    output_path = export_configuration(
        content,
        config.device_id,
    )

    print("AMPROAM Configuration Generator")
    print("-" * 50)
    print(f"Device: {config.device_id}")
    print(f"SSIDs: {len(config.ssids)}")
    print(f"Output: {output_path}")
    print("Mode: LAB PREVIEW")
    print("Configuration generated successfully.")
