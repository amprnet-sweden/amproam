from ipaddress import IPv4Address, ip_address
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class RadiusConfig(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        hide_input_in_errors=True,
    )

    primary: str
    secondary: str

    authentication_port: int = Field(
        default=1812,
        ge=1812,
        le=1812,
    )

    eap_method: Literal["EAP-TLS"] = "EAP-TLS"

    expected_server_name: Literal[
        "amproam.amprnet.se"
    ] = "amproam.amprnet.se"

    secret_reference: str = Field(
        pattern=r"^[A-Z_][A-Z0-9_]*$",
        max_length=128,
    )

    @field_validator("primary", "secondary")
    @classmethod
    def validate_address(cls, value: str) -> str:
        try:
            address = ip_address(value)
        except ValueError:
            raise ValueError(
                "Invalid RADIUS IP address"
            ) from None

        if not isinstance(address, IPv4Address):
            raise ValueError(
                "RADIUS requires IPv4 in this profile"
            )

        if (
            address.is_unspecified
            or address.is_loopback
            or address.is_multicast
            or address.is_link_local
            or address.is_reserved
            or int(address) == 0xFFFFFFFF
        ):
            raise ValueError(
                "Invalid unicast RADIUS address"
            )

        return str(address)

    @model_validator(mode="after")
    def validate_servers(self):
        if self.primary == self.secondary:
            raise ValueError(
                "Primary and secondary must be distinct"
            )

        return self
