import json
from pathlib import Path

import pytest
from pydantic import ValidationError

import main
from benchmark import BENCHMARK_PATH, load_benchmarks, validate_record
from generator import generate_openwrt
from network import generate_network
from power import Battery, DeviceLoad, calculate_power
from validator import NetworkConfig


@pytest.fixture
def config():
    return main.read_config(main.LAB_CONFIG)


@pytest.mark.parametrize('address', ["fe80::1%eth0", "fe80::1%x'\nconfig wifi-iface", '0.0.0.0', '224.0.0.1', '127.0.0.1'])
def test_unsafe_radius(config, address):
    data = config.model_dump()
    data['ssids'][0]['radius']['primary'] = address
    with pytest.raises(ValidationError):
        NetworkConfig.model_validate(data)


def test_mutated_config(config):
    config.ssids[0].name = "unauthorized-ssid"
    with pytest.raises(ValidationError):
        generate_openwrt(config)


@pytest.mark.parametrize('uplink', ['amproam', 'br-amproam'])
def test_uplink_collision(config, uplink):
    with pytest.raises(ValueError):
        generate_network(config, uplink)


def test_duplicate_headers(tmp_path):
    path = tmp_path / 'duplicate.csv'
    header = BENCHMARK_PATH.read_text(encoding='utf-8-sig').splitlines()[0]
    path.write_text(header + ',run_id\n', encoding='utf-8')
    with pytest.raises(ValueError, match='Duplicate benchmark columns'):
        load_benchmarks(path)


def test_invalid_digest():
    with pytest.raises(ValueError, match='SHA-256'):
        validate_record({'image_sha256': 'wrong'})


def test_power_overflow():
    battery = Battery(voltage=1e308, usable_capacity_ah=1e308)
    with pytest.raises(ValueError, match='numeric range'):
        calculate_power(battery, [DeviceLoad(name='AP', watts=20.0)])


def test_mutated_load():
    load = DeviceLoad(name='AP', watts=20.0)
    load.efficiency = 0.0
    with pytest.raises(ValidationError):
        calculate_power(Battery(voltage=12.0, usable_capacity_ah=250.0), [load])


def test_package_preserves_previous(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'OUTPUT_DIR', tmp_path)
    args = main.build_parser().parse_args(['generate', '--radio', 'radio0', '--uplink', 'eth1'])
    main.command_generate(args)
    first = tmp_path / 'openwrt-one-package'
    marker = first / 'marker'
    marker.write_text('keep')
    main.command_generate(args)
    assert marker.read_text() == 'keep'
    assert len(list(tmp_path.iterdir())) == 2


def test_failed_package_not_published(tmp_path, monkeypatch):
    monkeypatch.setattr(main, 'OUTPUT_DIR', tmp_path)
    original = Path.write_text
    def fail(self, *args, **kwargs):
        if self.name == 'network.uci':
            raise OSError('synthetic failure')
        return original(self, *args, **kwargs)
    monkeypatch.setattr(Path, 'write_text', fail)
    args = main.build_parser().parse_args(['generate', '--radio', 'radio0', '--uplink', 'eth1'])
    with pytest.raises(OSError):
        main.command_generate(args)
    assert not list(tmp_path.iterdir())


def test_benchmark_json(tmp_path, capsys):
    path = tmp_path / 'empty.csv'
    path.write_text(BENCHMARK_PATH.read_text(encoding='utf-8-sig'), encoding='utf-8')
    args = main.build_parser().parse_args(['benchmark', '--file', str(path)])
    main.command_benchmark(args)
    assert json.loads(capsys.readouterr().out)['recorded_runs'] == 0


def test_cli_redacts_invalid_input(tmp_path, monkeypatch, capsys, config):
    data = config.model_dump()
    data['ssids'][0]['radius']['secret_reference'] = 'private value with spaces'
    path = tmp_path / 'invalid.json'
    path.write_text(json.dumps(data))
    monkeypatch.setattr('sys.argv', ['main.py', 'validate', '--config', str(path)])
    assert main.main() == 1
    assert 'private value with spaces' not in capsys.readouterr().err
