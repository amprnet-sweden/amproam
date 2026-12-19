from ipaddress import (
    IPv4Address,
    IPv4Interface,
    IPv4Network,
)
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    model_validator,
)


RFC1918 = (
    IPv4Network("10.0.0.0/8"),
    IPv4Network("172.16.0.0/12"),
    IPv4Network("192.168.0.0/16"),
)

AMPRNET = IPv4Network("44.0.0.0/8")


class TopologyConfig(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        strict=True,
        hide_input_in_errors=True,
    )

    profile: Literal["lab", "amprnet"] = "lab"

    uplink_cidr: str
    upstream_gateway: str
    client_gateway_cidr: str

    dhcp_start: int = Field(default=100, ge=2)
    dhcp_limit: int = Field(default=100, ge=1)

    dns_servers: list[str] = Field(
        default_factory=list,
        max_length=4,
    )

    protected_networks: list[str] = Field(
        default_factory=list,
        max_length=128,
    )

    @model_validator(mode="after")
    def validate_topology(self):
        try:
            uplink = IPv4Interface(self.uplink_cidr)
            gateway = IPv4Address(self.upstream_gateway)

            dns_servers = [
                IPv4Address(value)
                for value in self.dns_servers
            ]
            client = IPv4Interface(self.client_gateway_cidr)
            protected = [
                IPv4Network(item, strict=True)
                for item in self.protected_networks
            ]
        except ValueError:
            raise ValueError(
                "Invalid IPv4 topology configuration"
            ) from None

        if (
            "/" not in self.uplink_cidr
            or "/" not in self.client_gateway_cidr
        ):
            raise ValueError("Explicit subnet prefixes required")

        if uplink.network.prefixlen > 30:
            raise ValueError(
                "Uplink /31 and /32 require separate routing support"
            )

        if self.profile == "amprnet" and uplink.ip not in AMPRNET:
            raise ValueError("AMPRnet profile requires a 44 address")

        for address in (uplink.ip, gateway):
            if (
                address.is_unspecified
                or address.is_loopback
                or address.is_multicast
                or address.is_link_local
                or address.is_reserved
            ):
                raise ValueError("Invalid upstream unicast address")

        if uplink.network.prefixlen == 0:
            raise ValueError("Invalid default-route uplink subnet")

        if self.profile == "amprnet":
            if not uplink.network.subnet_of(AMPRNET):
                raise ValueError("AMPRnet subnet outside 44/8")

        if len(dns_servers) != len(set(dns_servers)):
            raise ValueError("Duplicate DNS servers")

        for server in dns_servers:
            if (
                server.is_unspecified
                or server.is_loopback
                or server.is_multicast
                or server.is_link_local
                or server.is_reserved
                or server in client.network
                or server == uplink.ip
            ):
                raise ValueError("Invalid upstream DNS server")

        self.dns_servers = [
            str(server) for server in dns_servers
        ]

        if gateway not in uplink.network:
            raise ValueError("Gateway outside uplink subnet")

        for address in (uplink.ip, gateway):
            if address in (
                uplink.network.network_address,
                uplink.network.broadcast_address,
            ):
                raise ValueError("Invalid upstream host address")

        if gateway == uplink.ip:
            raise ValueError("Gateway conflicts with AP address")

        if not any(
            client.network.subnet_of(net) for net in RFC1918
        ):
            raise ValueError("Client network must be RFC1918")

        if client.network.overlaps(uplink.network):
            raise ValueError("Client and upstream networks overlap")

        if client.ip in (
            client.network.network_address,
            client.network.broadcast_address,
        ):
            raise ValueError("Invalid client gateway address")

        first = int(client.network.network_address) + self.dhcp_start
        last = first + self.dhcp_limit - 1

        if last >= int(client.network.broadcast_address):
            raise ValueError("DHCP pool exceeds usable subnet")

        if first <= int(client.ip) <= last:
            raise ValueError("DHCP pool includes gateway")

        if any(net.prefixlen == 0 for net in protected):
            raise ValueError("Default route cannot be a protected subnet")

        self.uplink_cidr = str(uplink)
        self.upstream_gateway = str(gateway)
        self.client_gateway_cidr = str(client)
        self.protected_networks = sorted(
            {str(net) for net in protected}
        )

        return self

    def blocked_destinations(self) -> list[str]:
        config = type(self).model_validate(self.model_dump())
        uplink = IPv4Interface(config.uplink_cidr)

        networks = {
            str(uplink.network),
            *map(str, RFC1918),
            "169.254.0.0/16",
            "100.64.0.0/10",
            *config.protected_networks,
        }

        return sorted(networks)
