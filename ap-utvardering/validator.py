
from radius import RadiusConfig
from topology import TopologyConfig
from ipaddress import IPv4Interface, IPv4Address
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)

from hardware import HardwareDatabase, load_database


class StrictModel(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        hide_input_in_errors=True,
    )


class SSIDConfig(StrictModel):
    name: Literal["amproam"]
    security: Literal["wpa2-enterprise"]
    client_isolation: Literal[True] = True
    radius: RadiusConfig


class NetworkConfig(StrictModel):
    device_id: str = Field(pattern=r"^[a-z0-9-]+$")
    country: Literal["SE"] = "SE"

    topology: TopologyConfig
    ssids: list[SSIDConfig] = Field(min_length=1, max_length=1)

    @model_validator(mode="after")
    def validate_network(self):
        client = IPv4Interface(
            self.topology.client_gateway_cidr
        )

        upstream = IPv4Interface(
            self.topology.uplink_cidr
        )

        radius = self.ssids[0].radius

        for address in (radius.primary, radius.secondary):
            ip = IPv4Address(address)

            if ip in client.network or ip == upstream.ip:
                raise ValueError(
                    "RADIUS server conflicts with AP or client network"
                )

        return self


def validate_device(
    config: NetworkConfig,
    database: HardwareDatabase | None = None,
) -> list[str]:

    config = NetworkConfig.model_validate(config.model_dump())

    if database is None:
        database = load_database()

    device = database.get_device(config.device_id)

    if device.platform != "openwrt":
        raise ValueError(
            f"Unsupported generator platform: {device.platform}"
        )

    return [
        f"Selected device: {device.model}",
        f"Platform: {device.platform}",
        f"Firmware: {device.firmware}",
        f"SSID count: {len(config.ssids)}",
        "Hardware interoperability remains unverified.",
        "Laboratory validation required before deployment.",
    ]
