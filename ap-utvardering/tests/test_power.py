
import pytest
from pydantic import ValidationError

from power import Battery, DeviceLoad, calculate_power


@pytest.fixture
def battery():
    return Battery(
        voltage=12.0,
        usable_capacity_ah=250.0,
    )


@pytest.fixture
def load():
    return DeviceLoad(
        name="Laboratory AP",
        watts=20.0,
        quantity=1,
        efficiency=0.90,
        evidence="estimated",
    )


def test_battery_energy(battery):
    assert battery.energy_wh == 3000.0


def test_device_power(load):
    assert load.device_power_w == 20.0


def test_conversion_efficiency(load):
    assert load.battery_power_w == pytest.approx(
        22.222222
    )


def test_total_power(battery, load):
    result = calculate_power(
        battery, [load], overhead_w=5.0
    )

    assert result["battery_power_w"] == pytest.approx(
        27.222222
    )


def test_runtime(battery, load):
    result = calculate_power(
        battery, [load], overhead_w=5.0
    )

    assert result["runtime_hours"] == pytest.approx(
        110.2040816
    )


def test_multiple_access_points(battery):
    load = DeviceLoad(
        name="AP",
        watts=20.0,
        quantity=3,
        efficiency=1.0,
    )

    result = calculate_power(battery, [load])

    assert result["device_power_w"] == 60.0
    assert result["runtime_hours"] == 50.0


def test_multiple_device_types(battery):
    loads = [
        DeviceLoad(name="AP", watts=20.0),
        DeviceLoad(name="Switch", watts=10.0),
        DeviceLoad(name="Router", watts=10.0),
    ]

    result = calculate_power(battery, loads)

    assert result["battery_power_w"] == 40.0
    assert result["runtime_hours"] == 75.0


def test_daily_energy(battery, load):
    result = calculate_power(battery, [load])

    assert result["daily_energy_kwh"] == pytest.approx(
        0.533333333
    )


def test_annual_cost(battery):
    load = DeviceLoad(name="AP", watts=20.0)

    result = calculate_power(
        battery,
        [load],
        electricity_price=1.5,
    )

    assert result["annual_energy_cost_sek"] == (
        pytest.approx(262.8)
    )


def test_evidence_preserved(battery, load):
    result = calculate_power(battery, [load])

    assert result["evidence"] == ["estimated"]
    assert result["result_type"] == "runtime-estimate"


@pytest.mark.parametrize("voltage", [0.0, -12.0])
def test_invalid_voltage(voltage):
    with pytest.raises(ValidationError):
        Battery(
            voltage=voltage,
            usable_capacity_ah=250.0,
        )


@pytest.mark.parametrize("efficiency", [0.0, -0.5, 1.1])
def test_invalid_efficiency(efficiency):
    with pytest.raises(ValidationError):
        DeviceLoad(
            name="AP",
            watts=20.0,
            efficiency=efficiency,
        )


def test_negative_consumption():
    with pytest.raises(ValidationError):
        DeviceLoad(name="AP", watts=-10.0)


def test_empty_loads(battery):
    with pytest.raises(ValueError):
        calculate_power(battery, [])


def test_zero_total_load(battery):
    load = DeviceLoad(name="AP", watts=0.0)

    with pytest.raises(ValueError):
        calculate_power(battery, [load])


def test_negative_overhead(battery, load):
    with pytest.raises(ValueError):
        calculate_power(
            battery, [load], overhead_w=-5.0
        )


def test_negative_price(battery, load):
    with pytest.raises(ValueError):
        calculate_power(
            battery,
            [load],
            electricity_price=-1.0,
        )


def test_invalid_evidence():
    with pytest.raises(ValidationError):
        DeviceLoad(
            name="AP",
            watts=20.0,
            evidence="unknown",
        )


def test_infinite_consumption():
    with pytest.raises(ValidationError):
        DeviceLoad(
            name="AP",
            watts=float("inf"),
        )
