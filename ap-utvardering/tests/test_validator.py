
import json
from copy import deepcopy

import pytest
from pydantic import ValidationError

from hardware import (
    DATABASE_PATH,
    HardwareDatabase,
    load_database,
)


@pytest.fixture
def raw_database():
    with DATABASE_PATH.open(
        "r", encoding="utf-8-sig"
    ) as file:
        return json.load(file)


def test_database_load():
    database = load_database()

    assert database.schema_version == 3
    assert len(database.hardware) > 0


def test_duplicate_hardware_id(raw_database):
    data = deepcopy(raw_database)
    data["hardware"].append(data["hardware"][0])

    with pytest.raises(ValidationError):
        HardwareDatabase.model_validate(data)


def test_invalid_price(raw_database):
    data = deepcopy(raw_database)
    data["hardware"][0]["approx_price_sek"] = (
        "https://example.com/product"
    )

    with pytest.raises(ValidationError):
        HardwareDatabase.model_validate(data)


def test_invalid_power_type(raw_database):
    data = deepcopy(raw_database)
    data["hardware"][0]["power_reference_type"] = 1286

    with pytest.raises(ValidationError):
        HardwareDatabase.model_validate(data)


def test_negative_power(raw_database):
    data = deepcopy(raw_database)
    data["hardware"][0]["power_reference_w"] = -10

    with pytest.raises(ValidationError):
        HardwareDatabase.model_validate(data)


def test_unknown_power(raw_database):
    data = deepcopy(raw_database)
    data["hardware"][0]["amproam_measured_w"] = None

    database = HardwareDatabase.model_validate(data)

    assert database.hardware[0].amproam_measured_w is None


def test_missing_required_field(raw_database):
    data = deepcopy(raw_database)
    del data["hardware"][0]["manufacturer"]

    with pytest.raises(ValidationError):
        HardwareDatabase.model_validate(data)


def test_unsupported_platform(raw_database):
    data = deepcopy(raw_database)
    data["hardware"][0]["platform"] = "unknown"

    with pytest.raises(ValidationError):
        HardwareDatabase.model_validate(data)


def test_unexpected_field(raw_database):
    data = deepcopy(raw_database)
    data["hardware"][0]["unknown_field"] = True

    with pytest.raises(ValidationError):
        HardwareDatabase.model_validate(data)


def test_device_lookup():
    database = load_database()
    device = database.get_device("openwrt-one")

    assert device.id == "openwrt-one"
    assert device.platform == "openwrt"


def test_unknown_device():
    database = load_database()

    with pytest.raises(KeyError):
        database.get_device("nonexistent-device")


def test_platform_filter():
    database = load_database()
    devices = database.filter_platform("openwrt")

    assert len(devices) > 0
    assert all(
        device.platform == "openwrt"
        for device in devices
    )


def test_revised_hardware_criteria():
    database = load_database()

    assert "Single SSID named amproam" in (
        database.evaluation_criteria.required
    )

    assert "Multiple SSID capability" in (
        database.evaluation_criteria.optional
    )


def test_confirmed_raspberry_pi_baseline():
    database = load_database()
    device = database.get_device("raspberry-pi-baseline")

    assert device.model == "Raspberry Pi 3 Model B"
    assert device.amproam_profile_status == (
        "reported-current-baseline"
    )


def test_openwrt_one_pending_lab():
    database = load_database()
    device = database.get_device("openwrt-one")

    assert device.amproam_profile_status == "pending-lab"
    assert device.amproam_measured_w is None


def test_invalid_profile_status(raw_database):
    raw_database["hardware"][0]["amproam_profile_status"] = (
        "deployment-approved"
    )

    with pytest.raises(ValidationError):
        HardwareDatabase.model_validate(raw_database)
