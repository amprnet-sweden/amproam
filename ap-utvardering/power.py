
from math import isfinite
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PowerModel(BaseModel):
    model_config = ConfigDict(
        strict=True,
        extra="forbid",
        allow_inf_nan=False,
    )


class Battery(PowerModel):
    voltage: float = Field(gt=0)
    usable_capacity_ah: float = Field(gt=0)

    @property
    def energy_wh(self) -> float:
        return self.voltage * self.usable_capacity_ah


class DeviceLoad(PowerModel):
    name: str = Field(min_length=1)
    watts: float = Field(ge=0)
    quantity: int = Field(default=1, ge=1)
    efficiency: float = Field(default=1.0, gt=0, le=1)

    evidence: Literal[
        "measured",
        "vendor-reference",
        "estimated",
    ] = "estimated"

    @property
    def device_power_w(self) -> float:
        return self.watts * self.quantity

    @property
    def battery_power_w(self) -> float:
        return self.device_power_w / self.efficiency


def calculate_power(
    battery: Battery,
    loads: list[DeviceLoad],
    overhead_w: float = 0.0,
    electricity_price: float = 0.0,
) -> dict:

    if not isfinite(overhead_w) or overhead_w < 0:
        raise ValueError("Invalid overhead consumption")

    if (
        not isfinite(electricity_price)
        or electricity_price < 0
    ):
        raise ValueError("Invalid electricity price")

    if not loads:
        raise ValueError("At least one device is required")

    battery = Battery.model_validate(battery.model_dump())
    loads = [DeviceLoad.model_validate(load.model_dump()) for load in loads]

    device_power = sum(
        load.device_power_w for load in loads
    )

    converted_power = sum(
        load.battery_power_w for load in loads
    )

    total_power = converted_power + overhead_w

    if not all(isfinite(x) for x in (battery.energy_wh, device_power, converted_power, total_power)):
        raise ValueError("Power calculation exceeds numeric range")

    if total_power <= 0:
        raise ValueError("Total load must be positive")

    runtime = battery.energy_wh / total_power
    daily_kwh = total_power * 24 / 1000
    annual_kwh = daily_kwh * 365

    if not all(isfinite(x) for x in (runtime, daily_kwh, annual_kwh, annual_kwh * electricity_price)):
        raise ValueError("Power calculation exceeds numeric range")

    return {
        "battery_energy_wh": battery.energy_wh,
        "device_power_w": device_power,
        "conversion_losses_w": (
            converted_power - device_power
        ),
        "overhead_w": overhead_w,
        "battery_power_w": total_power,
        "runtime_hours": runtime,
        "runtime_days": runtime / 24,
        "daily_energy_kwh": daily_kwh,
        "annual_energy_kwh": annual_kwh,
        "annual_energy_cost_sek": (
            annual_kwh * electricity_price
        ),
        "evidence": sorted({
            load.evidence for load in loads
        }),
        "result_type": "runtime-estimate",
    }


if __name__ == "__main__":
    battery = Battery(
        voltage=12.0,
        usable_capacity_ah=250.0,
    )

    loads = [
        DeviceLoad(
            name="Synthetic laboratory AP",
            watts=20.0,
            quantity=1,
            efficiency=0.90,
            evidence="estimated",
        )
    ]

    result = calculate_power(
        battery=battery,
        loads=loads,
        overhead_w=5.0,
        electricity_price=1.5,
    )

    print("AMPROAM Power Calculator")
    print("-" * 50)
    print("Scenario: Synthetic estimate")
    print()

    for key, value in result.items():
        if isinstance(value, float):
            print(f"{key}: {value:.2f}")
        else:
            print(f"{key}: {value}")
