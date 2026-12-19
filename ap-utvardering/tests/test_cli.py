
import json
import subprocess
import sys
from pathlib import Path

import pytest

import main


BASE_DIR = Path(__file__).resolve().parents[1]


def run_cli(*args):
    return subprocess.run(
        [
            sys.executable,
            str(BASE_DIR / "main.py"),
            *args,
        ],
        cwd=BASE_DIR,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={
            **__import__("os").environ,
            "PYTHONIOENCODING": "utf-8",
        },
    )


def test_help():
    result = run_cli("--help")

    assert result.returncode == 0
    assert "hardware" in result.stdout
    assert "generate" in result.stdout


def test_version():
    result = run_cli("--version")

    assert result.returncode == 0
    assert main.VERSION in result.stdout


def test_status():
    result = run_cli("status")

    assert result.returncode == 0
    assert "Offline preview" in result.stdout


def test_hardware_list():
    result = run_cli("hardware")

    assert result.returncode == 0
    assert "openwrt-one" in result.stdout


def test_platform_filter():
    result = run_cli(
        "hardware", "--platform", "openwrt"
    )

    assert result.returncode == 0
    assert "openwrt-one" in result.stdout
    assert "cap-ax" not in result.stdout


def test_device_lookup():
    result = run_cli(
        "hardware", "--device", "openwrt-one"
    )

    assert result.returncode == 0

    device = json.loads(result.stdout)

    assert device["id"] == "openwrt-one"


def test_unknown_device():
    result = run_cli(
        "hardware", "--device", "unknown"
    )

    assert result.returncode != 0
    assert "Error" in result.stderr


def test_validate():
    result = run_cli("validate")

    assert result.returncode == 0
    assert "Input validation successful" in result.stdout


def test_missing_config():
    result = run_cli(
        "validate",
        "--config",
        "nonexistent.json",
    )

    assert result.returncode != 0


def test_generate_package(tmp_path, monkeypatch):
    monkeypatch.setattr(
        main, "OUTPUT_DIR", tmp_path
    )

    args = main.build_parser().parse_args([
        "generate",
        "--radio", "radio0",
        "--uplink", "eth1",
    ])

    main.command_generate(args)

    package = tmp_path / "openwrt-one-package"

    assert package.is_dir()

    expected = {
        "wireless.uci",
        "network.uci",
        "dhcp.uci",
        "firewall.uci",
        "firewall.json",
        "manifest.json",
    }

    assert {
        path.name for path in package.iterdir()
    } == expected

    manifest = json.loads(
        (package / "manifest.json").read_text(
            encoding="utf-8"
        )
    )

    assert manifest["deployment_ready"] is False
    assert manifest["mode"] == "lab-preview"


def test_missing_radio():
    result = run_cli(
        "generate", "--uplink", "eth1"
    )

    assert result.returncode != 0


def test_invalid_radio():
    result = run_cli(
        "generate",
        "--radio", "invalid",
        "--uplink", "eth1",
    )

    assert result.returncode != 0


def test_power_calculation():
    result = run_cli(
        "power",
        "--voltage", "12",
        "--capacity", "250",
        "--watts", "20",
        "--quantity", "2",
        "--efficiency", "0.9",
        "--overhead", "5",
    )

    assert result.returncode == 0

    data = json.loads(result.stdout)

    assert data["runtime_hours"] == pytest.approx(
        60.6741573
    )

    assert data["result_type"] == "runtime-estimate"


def test_invalid_power():
    result = run_cli(
        "power",
        "--voltage", "-12",
        "--capacity", "250",
        "--watts", "20",
    )

    assert result.returncode != 0


def test_empty_benchmark(tmp_path):
    from benchmark import BENCHMARK_PATH

    header = BENCHMARK_PATH.read_text(
        encoding="utf-8-sig"
    ).splitlines()[0]

    path = tmp_path / "empty.csv"
    path.write_text(
        header + "\n", encoding="utf-8"
    )

    result = run_cli(
        "benchmark", "--file", str(path)
    )

    assert result.returncode == 0
    assert "No experimental measurements" in result.stdout


def test_invalid_command():
    result = run_cli("invalid-command")

    assert result.returncode != 0
