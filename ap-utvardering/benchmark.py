
import csv
import re
from math import isfinite
from pathlib import Path
from statistics import median

from hardware import load_database


BASE_DIR = Path(__file__).resolve().parent
BENCHMARK_PATH = BASE_DIR / "data" / "benchmarks.csv"

INTEGER_FIELDS = {
    "ssid_count",
    "associated_clients",
    "active_clients",
    "auth_attempts",
    "auth_successes",
}

NUMERIC_FIELDS = {
    "auth_time_p95_ms",
    "aggregate_mbit_s",
    "p10_client_mbit_s",
    "rtt_p95_ms",
    "udp_jitter_ms",
    "udp_loss_pct",
    "avg_input_w",
    "peak_input_w",
    "energy_wh",
    "cpu_peak_pct",
    "ram_peak_mb",
    "restore_seconds",
}

GROUP_FIELDS = (
    "device_id",
    "hardware_rev",
    "firmware",
    "image_sha256",
    "scenario",
    "topology",
    "radio_settings",
    "ssid_count",
    "associated_clients",
    "active_clients",
    "meter_boundary",
)

REQUIRED_FIELDS = {
    "run_id",
    *GROUP_FIELDS,
    *INTEGER_FIELDS,
    *NUMERIC_FIELDS,
}


def parse_number(value, field):
    if value is None or not value.strip():
        return None

    number = (
        int(value)
        if field in INTEGER_FIELDS
        else float(value)
    )

    if (isinstance(number, float) and not isfinite(number)) or number < 0:
        raise ValueError(f"Invalid value for {field}")

    if field in {"udp_loss_pct", "cpu_peak_pct"}:
        if number > 100:
            raise ValueError(f"{field} exceeds 100%")

    return number


def load_benchmarks(
    path: Path = BENCHMARK_PATH,
) -> list[dict]:

    database = load_database()
    records = []
    run_ids = set()

    with path.open(
        "r", encoding="utf-8-sig", newline=""
    ) as file:

        reader = csv.DictReader(file)

        if reader.fieldnames and len(reader.fieldnames) != len(set(reader.fieldnames)):
            raise ValueError("Duplicate benchmark columns")

        if not REQUIRED_FIELDS.issubset(
            reader.fieldnames or []
        ):
            raise ValueError(
                "Missing benchmark columns"
            )

        for line, row in enumerate(reader, start=2):
            try:
                if None in row or None in row.values():
                    raise ValueError("Malformed CSV row")

                record = {
                    key: value.strip()
                    for key, value in row.items()
                }

                run_id = record["run_id"]

                if not run_id:
                    raise ValueError("Missing run ID")

                if run_id in run_ids:
                    raise ValueError("Duplicate run ID")

                database.get_device(record["device_id"])

                for field in INTEGER_FIELDS | NUMERIC_FIELDS:
                    record[field] = parse_number(
                        record[field], field
                    )

                validate_record(record)

                run_ids.add(run_id)
                records.append(record)

            except (ValueError, KeyError) as error:
                raise ValueError(
                    f"Benchmark line {line}: {error}"
                ) from error

    return records


def validate_record(record: dict) -> None:

    digest = record.get("image_sha256")
    if digest and not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
        raise ValueError("Invalid firmware SHA-256")

    associated = record["associated_clients"]
    active = record["active_clients"]

    if associated is not None and active is not None:
        if active > associated:
            raise ValueError(
                "Active clients exceed associated clients"
            )

    attempts = record["auth_attempts"]
    successes = record["auth_successes"]

    if attempts is not None and successes is not None:
        if successes > attempts:
            raise ValueError(
                "Authentication successes exceed attempts"
            )

    average = record["avg_input_w"]
    peak = record["peak_input_w"]

    if average is not None and peak is not None:
        if average > peak:
            raise ValueError(
                "Average power exceeds peak power"
            )


def analyse_run(record: dict) -> dict:

    result = dict(record)

    attempts = record["auth_attempts"]
    successes = record["auth_successes"]
    throughput = record["aggregate_mbit_s"]
    power = record["avg_input_w"]

    result["auth_success_pct"] = (
        (successes / attempts) * 100
        if attempts is not None
        and attempts > 0
        and successes is not None
        else None
    )

    result["mbit_per_joule"] = (
        throughput / power
        if throughput is not None
        and power is not None
        and power > 0
        else None
    )

    if result["mbit_per_joule"] is not None and not isfinite(result["mbit_per_joule"]):
        raise ValueError("Energy efficiency exceeds numeric range")

    return result


def summarize_metric(
    records: list[dict],
    field: str,
) -> dict:

    values = [
        record[field]
        for record in records
        if record.get(field) is not None
    ]

    return {
        "samples": len(values),
        "median": median(values) if values else None,
        "minimum": min(values) if values else None,
        "maximum": max(values) if values else None,
    }


def summarize_benchmarks(records: list[dict]) -> list[dict]:

    groups = {}

    for record in records:
        if any(
            record.get(field) is None
            or record.get(field) == ""
            for field in GROUP_FIELDS
        ):
            continue

        key = tuple(
            record[field] for field in GROUP_FIELDS
        )

        groups.setdefault(key, []).append(
            analyse_run(record)
        )

    summaries = []

    for key, runs in groups.items():
        summary = dict(zip(GROUP_FIELDS, key))

        summary["runs"] = len(runs)

        for field in (
            "aggregate_mbit_s",
            "p10_client_mbit_s",
            "rtt_p95_ms",
            "avg_input_w",
            "auth_success_pct",
            "mbit_per_joule",
        ):
            summary[field] = summarize_metric(
                runs, field
            )

        summaries.append(summary)

    return summaries


if __name__ == "__main__":

    records = load_benchmarks()
    summaries = summarize_benchmarks(records)

    print("AMPROAM Benchmark Analyser")
    print("-" * 50)
    print(f"Recorded runs: {len(records)}")

    if not records:
        print("No experimental measurements available.")
        print("Benchmark template is ready for lab testing.")
    else:
        print(f"Comparable groups: {len(summaries)}")

        grouped_runs = sum(
            summary["runs"] for summary in summaries
        )

        print(
            f"Incomplete runs excluded: "
            f"{len(records) - grouped_runs}"
        )

        for summary in summaries:
            print()

            for key, value in summary.items():
                print(f"{key}: {value}")
