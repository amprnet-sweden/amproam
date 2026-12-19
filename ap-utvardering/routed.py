import re
from ipaddress import IPv4Interface

from radius import RadiusConfig
from topology import TopologyConfig


def generate_routed_network(
    topology: TopologyConfig,
    uplink: str,
) -> str:
    topology = TopologyConfig.model_validate(
        topology.model_dump()
    )

    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,15}", uplink):
        raise ValueError("Invalid uplink interface")

    if uplink in {"br-amproam", "amproam", "amproam_up", "lo"}:
        raise ValueError("Reserved uplink interface")

    upstream = IPv4Interface(topology.uplink_cidr)
    client = IPv4Interface(topology.client_gateway_cidr)

    dns_lines = "".join(
        f"    list dns '{server}'\n"
        for server in topology.dns_servers
    )

    return f"""# AMPROAM routed network - LAB PREVIEW ONLY
# DNS resolvers and management access require review.

config interface 'amproam_up'
    option device '{uplink}'
    option proto 'static'
    option ipaddr '{upstream.ip}'
    option netmask '{upstream.netmask}'
    option gateway '{topology.upstream_gateway}'
    option peerdns '0'
{dns_lines}    option delegate '0'

config device 'amproam_bridge'
    option name 'br-amproam'
    option type 'bridge'
    option bridge_empty '1'

config interface 'amproam'
    option device 'br-amproam'
    option proto 'static'
    option ipaddr '{client.ip}'
    option netmask '{client.netmask}'
    option delegate '0'
"""


def generate_dhcp(topology: TopologyConfig) -> str:
    topology = TopologyConfig.model_validate(
        topology.model_dump()
    )

    return f"""# AMPROAM DHCP - LAB PREVIEW ONLY

config dhcp 'amproam'
    option interface 'amproam'
    option start '{topology.dhcp_start}'
    option limit '{topology.dhcp_limit}'
    option leasetime '12h'
    option dhcpv4 'server'
    option dhcpv6 'disabled'
    option ra 'disabled'
    option ndp 'disabled'

config dhcp 'amproam_up'
    option interface 'amproam_up'
    option ignore '1'
    option dhcpv6 'disabled'
    option ra 'disabled'
"""


def generate_routed_firewall(
    topology: TopologyConfig,
    radius: RadiusConfig,
) -> str:
    topology = TopologyConfig.model_validate(
        topology.model_dump()
    )

    radius = RadiusConfig.model_validate(
        radius.model_dump()
    )

    client = IPv4Interface(
        topology.client_gateway_cidr
    )

    blocked = sorted({
        *topology.blocked_destinations(),
        f"{radius.primary}/32",
        f"{radius.secondary}/32",
    })

    blocked_lines = "\n".join(
        f"    list dest_ip '{network}'"
        for network in blocked
    )

    return f"""# AMPROAM firewall4 - LAB PREVIEW ONLY
# Review existing zones, rules and management before merging.
# Never replace a live firewall with this preview.

config defaults
    option input 'REJECT'
    option output 'ACCEPT'
    option forward 'REJECT'
    option synflood_protect '1'
    option drop_invalid '1'

config zone 'amproam_clients'
    option name 'amproam'
    list network 'amproam'
    option input 'REJECT'
    option output 'ACCEPT'
    option forward 'REJECT'

config zone 'amproam_uplink'
    option name 'upstream'
    list network 'amproam_up'
    option input 'REJECT'
    option output 'ACCEPT'
    option forward 'REJECT'
    option masq '1'
    option masq6 '0'
    option mtu_fix '1'
    list masq_src '{client.network}'

config rule 'allow_client_dhcp'
    option name 'Allow client DHCP'
    option src 'amproam'
    option proto 'udp'
    option dest_port '67'
    option family 'ipv4'
    option target 'ACCEPT'

config rule 'allow_client_dns'
    option name 'Allow client DNS'
    option src 'amproam'
    list proto 'tcp'
    list proto 'udp'
    option dest_port '53'
    list src_ip '{client.network}'
    list dest_ip '{client.ip}'
    option family 'ipv4'
    option target 'ACCEPT'

config rule 'block_protected'
    option name 'Block protected destinations'
    option src 'amproam'
    option dest 'upstream'
    option proto 'all'
    option family 'ipv4'
{blocked_lines}
    option target 'REJECT'

config rule 'block_ipv6_forwarding'
    option name 'Block client IPv6 forwarding'
    option src 'amproam'
    option dest 'upstream'
    option proto 'all'
    option family 'ipv6'
    option target 'REJECT'

config rule 'allow_client_ipv4'
    option name 'Allow permitted client IPv4'
    option src 'amproam'
    option dest 'upstream'
    option family 'ipv4'
    option proto 'all'
    list src_ip '{client.network}'
    option target 'ACCEPT'
"""
