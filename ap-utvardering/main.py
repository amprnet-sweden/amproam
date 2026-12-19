
import argparse
import json
import sys
import tempfile
from uuid import uuid4
from pydantic import ValidationError
from jinja2 import TemplateError
from pathlib import Path

from hardware import load_database
from validator import NetworkConfig, validate_device
from generator import generate_openwrt, OUTPUT_DIR
from network import generate_network
from firewall import (
    generate_firewall_policy,
    generate_firewall_uci,
)
from routed import generate_dhcp
from power import Battery, DeviceLoad, calculate_power
from benchmark import load_benchmarks, summarize_benchmarks


VERSION = "0.2.0"
BASE_DIR = Path(__file__).resolve().parent
LAB_CONFIG = BASE_DIR / "data" / "lab-network.json"


def read_config(path):
    return NetworkConfig.model_validate_json(
        Path(path).read_text(encoding="utf-8-sig")
    )


def command_hardware(args):
    database = load_database()

    if args.device:
        device = database.get_device(args.device)
        print(device.model_dump_json(indent=4))
        return

    devices = database.hardware

    if args.platform:
        devices = database.filter_platform(
            args.platform
        )

    print(f"{'DEVICE ID':<24} {'PLATFORM':<18} MODEL")
    print("-" * 80)

    for device in devices:
        print(
            f"{device.id:<24} "
            f"{device.platform:<18} "
            f"{device.model}"
        )

    print(f"\nHardware entries: {len(devices)}")


def command_validate(args):
    config = read_config(args.config)

    for message in validate_device(config):
        print(message)

    print("\nInput validation successful.")


def command_generate(args):
    config = read_config(args.config)

    validate_device(config)

    wireless = generate_openwrt(
        config, radio=args.radio
    )

    network = generate_network(
        config, uplink=args.uplink
    )

    firewall = generate_firewall_policy(config)
    firewall_uci = generate_firewall_uci(config)
    dhcp = generate_dhcp(config.topology)

    manifest = {
        "generator_version": VERSION,
        "device_id": config.device_id,
        "mode": "lab-preview",
        "radio": args.radio,
        "uplink": args.uplink,
        "deployment_ready": False,
        "limitations": [
            "Unverified physical radio mapping",
            "Unverified physical uplink mapping",
            "Unresolved RADIUS secret references",
            "Secondary RADIUS BSS options and failover require firmware validation",
            "Wireless interfaces disabled",
            "Management interface not generated",
            "Country recorded but not applied to radio",
            "EAP-TLS policy and enterprise package unverified",
            "Configuration fragments only; never replace live UCI files",
            "Firewall4 rule compilation and ordering require lab validation",
            "Actual upstream subnet, gateway and protected networks require confirmation",
            "Upstream DNS resolver addresses and availability require confirmation",
            "IPv4-only client forwarding policy requires review",
            "Verify RADIUS requests use the AP assigned static source address",
            "Physical laboratory testing required",
        ],
    }

    files = {
        "wireless.uci": wireless,
        "network.uci": network,
        "firewall.uci": firewall_uci,
        "dhcp.uci": dhcp,
        "firewall.json": json.dumps(
            firewall, indent=4
        ),
        "manifest.json": json.dumps(
            manifest, indent=4
        ),
    }

    destination = (
        OUTPUT_DIR / f"{config.device_id}-package"
    )

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        destination = OUTPUT_DIR / f"{config.device_id}-package-{uuid4().hex[:12]}"

    with tempfile.TemporaryDirectory(prefix=".staging-", dir=OUTPUT_DIR) as temporary:
        staging = Path(temporary) / "package"
        staging.mkdir()
        for filename, content in files.items():
            (staging / filename).write_text(content, encoding="utf-8")
        staging.rename(destination)

    for filename in files:
        print(f"Generated: {destination / filename}")

    print("\nConfiguration package generated.")
    print("Mode: LAB PREVIEW")
    print("Deployment ready: NO")


def command_power(args):
    battery = Battery(
        voltage=args.voltage,
        usable_capacity_ah=args.capacity,
    )

    loads = [
        DeviceLoad(
            name="Access point",
            watts=args.watts,
            quantity=args.quantity,
            efficiency=args.efficiency,
            evidence=args.evidence,
        )
    ]

    result = calculate_power(
        battery=battery,
        loads=loads,
        overhead_w=args.overhead,
        electricity_price=args.price,
    )

    print(json.dumps(result, indent=4))


def command_benchmark(args):
    records = load_benchmarks(
        Path(args.file)
    )

    summaries = summarize_benchmarks(records)

    result = {
        "recorded_runs": len(records),
        "comparable_groups": len(summaries),
        "excluded_runs": len(records) - sum(
            summary["runs"]
            for summary in summaries
        ),
        "summaries": summaries,
    }

    if not records:
        result["message"] = "No experimental measurements available."

    print(json.dumps(result, indent=4, allow_nan=False))


def command_status(args):
    database = load_database()
    records = load_benchmarks()

    print(f"AMPROAM Toolkit v{VERSION}")
    print("-" * 50)

    print(f"Hardware entries: {len(database.hardware)}")
    print(f"Benchmark records: {len(records)}")
    print("Configuration platform: OpenWrt")
    print("Deployment mode: Offline preview")
    print("Physical validation: Pending")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="amproam",
        description=(
            "AMPROAM access point configuration "
            "and evaluation toolkit"
        ),
    )

    parser.add_argument(
        "--version",
        action="version",
        version=VERSION,
    )

    commands = parser.add_subparsers(
        dest="command",
        required=True,
    )

    hardware = commands.add_parser(
        "hardware",
        help="Inspect hardware registry",
    )

    selection = hardware.add_mutually_exclusive_group()
    selection.add_argument("--device")
    selection.add_argument("--platform", choices=["openwrt", "rutos", "routeros", "unifi", "Linux / hostapd"])
    hardware.set_defaults(handler=command_hardware)

    validate = commands.add_parser(
        "validate",
        help="Validate network input",
    )

    validate.add_argument(
        "--config", default=str(LAB_CONFIG)
    )

    validate.set_defaults(handler=command_validate)

    generate = commands.add_parser(
        "generate",
        help="Generate offline configuration package",
    )

    generate.add_argument(
        "--config", default=str(LAB_CONFIG)
    )

    generate.add_argument("--radio", required=True)
    generate.add_argument("--uplink", required=True)
    generate.set_defaults(handler=command_generate)

    power = commands.add_parser(
        "power",
        help="Estimate battery runtime",
    )

    power.add_argument(
        "--voltage", type=float, required=True
    )

    power.add_argument(
        "--capacity", type=float, required=True
    )

    power.add_argument(
        "--watts", type=float, required=True
    )

    power.add_argument(
        "--quantity", type=int, default=1
    )

    power.add_argument(
        "--efficiency", type=float, default=1.0
    )

    power.add_argument(
        "--overhead", type=float, default=0.0
    )

    power.add_argument(
        "--price", type=float, default=0.0
    )

    power.add_argument(
        "--evidence",
        choices=[
            "measured",
            "vendor-reference",
            "estimated",
        ],
        default="estimated",
    )

    power.set_defaults(handler=command_power)

    benchmark = commands.add_parser(
        "benchmark",
        help="Analyse benchmark records",
    )

    benchmark.add_argument(
        "--file",
        default=str(
            BASE_DIR / "data" / "benchmarks.csv"
        ),
    )

    benchmark.set_defaults(handler=command_benchmark)

    status = commands.add_parser(
        "status",
        help="Show toolkit status",
    )

    status.set_defaults(handler=command_status)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    try:
        args.handler(args)
        return 0

    except ValidationError as error:
        for item in error.errors(include_input=False, include_context=False, include_url=False):
            location = ".".join(str(part) for part in item["loc"])
            print(f"Error: invalid configuration at {location or 'root'} ({item['type']})", file=sys.stderr)
        return 1
    except (ValueError, KeyError, OSError, TemplateError, OverflowError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
