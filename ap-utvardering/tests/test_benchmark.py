
import csv

import pytest

from benchmark import (
    BENCHMARK_PATH,
    GROUP_FIELDS,
    load_benchmarks,
    parse_number,
    validate_record,
    analyse_run,
    summarize_metric,
    summarize_benchmarks,
)


@pytest.fixture
def record():
    return {
        "run_id": "synthetic-001",
        "device_id": "openwrt-one",
        "hardware_rev": "synthetic-revision",
        "firmware": "synthetic-firmware",
        "image_sha256": "a" * 64,
        "scenario": "synthetic-load",
        "topology": "single-ap",
        "radio_settings": "synthetic-radio",
        "ssid_count": 2,
        "associated_clients": 30,
        "active_clients": 20,
        "auth_attempts": 30,
        "auth_successes": 27,
        "auth_time_p95_ms": 850.0,
        "aggregate_mbit_s": 200.0,
        "p10_client_mbit_s": 5.0,
        "rtt_p95_ms": 12.0,
        "udp_jitter_ms": 2.0,
        "udp_loss_pct": 0.5,
        "avg_input_w": 10.0,
        "peak_input_w": 14.0,
        "energy_wh": 0.5,
        "cpu_peak_pct": 65.0,
        "ram_peak_mb": 128.0,
        "restore_seconds": None,
        "meter_boundary": "device-input",
    }


def write_csv(path, records):
    with BENCHMARK_PATH.open(
        encoding="utf-8-sig", newline=""
    ) as source:
        fields = next(csv.reader(source))

    with path.open(
        "w", encoding="utf-8", newline=""
    ) as destination:
        writer = csv.DictWriter(
            destination, fieldnames=fields
        )
        writer.writeheader()
        writer.writerows(records)


def test_empty_benchmark_file(tmp_path):
    path = tmp_path / "empty.csv"
    write_csv(path, [])

    assert load_benchmarks(path) == []


def test_load_synthetic_record(tmp_path, record):
    path = tmp_path / "synthetic.csv"
    write_csv(path, [record])

    records = load_benchmarks(path)

    assert len(records) == 1
    assert records[0]["active_clients"] == 20
    assert records[0]["restore_seconds"] is None


def test_duplicate_run_id(tmp_path, record):
    path = tmp_path / "duplicates.csv"
    write_csv(path, [record, record])

    with pytest.raises(ValueError):
        load_benchmarks(path)


def test_unknown_device(tmp_path, record):
    record["device_id"] = "unknown-device"

    path = tmp_path / "unknown.csv"
    write_csv(path, [record])

    with pytest.raises(ValueError):
        load_benchmarks(path)


def test_missing_columns(tmp_path):
    path = tmp_path / "invalid.csv"
    path.write_text(
        "run_id,device_id\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError):
        load_benchmarks(path)


def test_missing_measurement():
    assert parse_number("", "avg_input_w") is None


def test_zero_measurement():
    assert parse_number("0", "avg_input_w") == 0


@pytest.mark.parametrize(
    "value", ["-10", "nan", "inf", "invalid"]
)
def test_invalid_measurement(value):
    with pytest.raises(ValueError):
        parse_number(value, "avg_input_w")


def test_invalid_percentage():
    with pytest.raises(ValueError):
        parse_number("101", "udp_loss_pct")


def test_invalid_client_count(record):
    record["active_clients"] = 31

    with pytest.raises(ValueError):
        validate_record(record)


def test_invalid_authentication_count(record):
    record["auth_successes"] = 31

    with pytest.raises(ValueError):
        validate_record(record)


def test_invalid_power_measurement(record):
    record["avg_input_w"] = 15.0

    with pytest.raises(ValueError):
        validate_record(record)


def test_authentication_success_rate(record):
    result = analyse_run(record)

    assert result["auth_success_pct"] == 90.0


def test_energy_efficiency(record):
    result = analyse_run(record)

    assert result["mbit_per_joule"] == 20.0


def test_zero_power(record):
    record["avg_input_w"] = 0.0

    result = analyse_run(record)

    assert result["mbit_per_joule"] is None


def test_zero_authentication_attempts(record):
    record["auth_attempts"] = 0
    record["auth_successes"] = 0

    result = analyse_run(record)

    assert result["auth_success_pct"] is None


def test_missing_throughput(record):
    record["aggregate_mbit_s"] = None

    result = analyse_run(record)

    assert result["mbit_per_joule"] is None


def test_summary_statistics():
    records = [
        {"throughput": 100.0},
        {"throughput": 200.0},
        {"throughput": 300.0},
        {"throughput": None},
    ]

    result = summarize_metric(
        records, "throughput"
    )

    assert result["samples"] == 3
    assert result["median"] == 200.0
    assert result["minimum"] == 100.0
    assert result["maximum"] == 300.0


def test_empty_summary():
    result = summarize_metric([], "throughput")

    assert result["samples"] == 0
    assert result["median"] is None


def test_comparable_runs(record):
    second = dict(record)
    second["run_id"] = "synthetic-002"
    second["aggregate_mbit_s"] = 300.0

    results = summarize_benchmarks(
        [record, second]
    )

    assert len(results) == 1
    assert results[0]["runs"] == 2

    assert (
        results[0]["aggregate_mbit_s"]["median"]
        == 250.0
    )


@pytest.mark.parametrize("field", GROUP_FIELDS)
def test_incomplete_group(record, field):
    record[field] = None

    assert summarize_benchmarks([record]) == []


def test_different_client_loads(record):
    second = dict(record)
    second["run_id"] = "synthetic-002"
    second["associated_clients"] = 40

    results = summarize_benchmarks(
        [record, second]
    )

    assert len(results) == 2


def test_different_meter_boundaries(record):
    second = dict(record)
    second["run_id"] = "synthetic-002"
    second["meter_boundary"] = "battery-input"

    results = summarize_benchmarks(
        [record, second]
    )

    assert len(results) == 2
