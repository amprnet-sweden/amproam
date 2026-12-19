# amproam access point (Ansible)

Turns a Raspberry Pi into a WPA2-Enterprise access point (EAP-TLS, certificates only) that
authenticates against FreeRADIUS servers, and tells those RADIUS servers about the access point.

## What it does

On each Pi in `[amproam_aps]`:

- refuses to take a Wi-Fi interface that is in use, unless `ap_take_over=true` or `ap_wifi_cleanup=true`
- optional cleanup of an existing Wi-Fi setup (AccessPopup, NetworkManager Wi-Fi profiles,
  wpa_supplicant, dhcpcd), with a backup first
- hostapd with the SSID, WPA2-EAP and all RADIUS servers (failover in inventory order);
  clients cannot reach each other
- dnsmasq: DHCP and DNS for the clients, only on the Wi-Fi interface
- its own nftables tables (other firewall rules on the Pi are left alone): clients only reach
  DHCP/DNS/ping on the Pi and the Internet through the uplink with NAT
- starts at boot; checks at the end that the interface really is an access point

On each server in `[radius_servers]`:

- one FreeRADIUS client file per access point in `/etc/freeradius/3.0/clients.d/`
- ufw: RADIUS (udp 1812) allowed from each access point

The RADIUS secret per access point is generated once on the control machine in
`credentials/<host>/radius` and never shown or committed.

## RADIUS servers (`radius.yml`)

Sets up a FreeRADIUS 3 server (Ubuntu 24.04 / Debian 12+) for the access points:

- ufw: only SSH, RADIUS from the national eduroam servers (looked up at run time) and, optionally,
  the Zabbix agent port from the Zabbix server
- EAP-TLS only (PEAP, TTLS, MD5 ... refused); the default `testing123` secret is replaced
- certificates in `/etc/freeradius/3.0/certs/amproam`, copied from a bundle that is moved from a
  working server with `scp -3` (it never stays on the control machine)
- a revocation list (CRL) made on each server from its own copy of the CA (`/root/amproam-ca`)
  by `amproam-crl`, renewed by a daily timer; revoke with `sudo amproam-crl revoke <name/device|serial>`
  on every server
- the CRL's next-update date and the server certificate's end date in `/var/lib/amproam/`
  (Unix time, for monitoring: if either runs out, all logins fail)
- one log line per accepted/rejected login in `/var/log/amproam/auth.log` (UTC, 6 months)
- optional Zabbix agent 7.0 from the official Zabbix repository
- ends with test logins (certificate accepted, no certificate rejected, PEAP refused, a revoked
  throw-away certificate rejected)

The CA is created once, as root on the first server, with `files/amproam-ca.sh`: it writes
`/root/amproam-ca` (CA, server certificate, test client) and the bundle
`amproam-radius-bundle.tar`. Copy `/root/amproam-ca` to the other servers as well (the CRL is
made from it). User certificates, one per device: `files/amproam-user-cert.sh <amprid username> <device>`,
then `files/amproam-profiles.py <amprid username> <device>` for Apple and Windows profiles, always on
the same server (the serial counter is not shared). A lost device is revoked on its own
(`amproam-crl revoke <amprid username>/<device>`); the user's other devices keep working.

Run `radius.yml` first on a new server, then `ap.yml` for it so it learns the access points.

## Requirements

- Raspberry Pi OS / Debian 12 or newer on the Pi (Python 3.8+), NetworkManager or dhcpcd
- a radio that supports AP mode (`iw phy` lists `* AP`); the Pi 3/4/5 built-in Wi-Fi does
  (one SSID); many USB sticks support several SSIDs and dynamic VLANs
- **RADIUS servers:** Ubuntu 24.04 or Debian 12 or newer, reachable over SSH with a user that may use
  sudo. Nothing else needs to be installed in advance: `radius.yml` installs FreeRADIUS 3,
  `eapoltest`, ufw and (optionally) the Zabbix agent itself. What it does need is the
  certificate bundle `amproam-radius-bundle.tar` in that user's home directory before the first
  run: `ca.pem` (the CA that issued the users' certificates), `server.pem` + `server.key` (the
  RADIUS server certificate, the name that devices check) and a test client `client.pem` +
  `client.key` for the checks at the end. Copy it from a working server with
  `scp -3 old-server:amproam-radius-bundle.tar new-server:` so it passes through, but is never
  stored on, the control machine.
- **Control machine** (the computer you run `ansible-playbook` on): Ansible (ansible-core 2.14
  or newer; tested with 2.20) plus the collections `community.general` and `ansible.posix`
  (tested with 12.1 and 2.1), and SSH keys to all hosts. On Ubuntu/Debian:

  ```
  sudo apt install ansible        # the distribution package already includes both collections
  ```

  or, for a newer Ansible than the distribution has:

  ```
  sudo apt install pipx
  pipx install --include-deps ansible
  ansible-galaxy collection install -r requirements.yml
  ```

  Check with `ansible --version` and
  `ansible-galaxy collection list | grep -E 'community.general|ansible.posix'`.

## Use

```
cp inventory.example.ini inventory.ini      # then edit
ansible-playbook -i inventory.ini radius.yml -K -l radius1.example.org
ansible-playbook -i inventory.ini ap.yml -K -l radius1.example.org
ansible-playbook -i inventory.ini ap.yml -K -l pi1.example.org
```

Per-Pi variables are described at the top of `ap.yml`. Do not use the SSID `eduroam` before the
network is actually connected to eduroam.

## Documentation (Swedish)

- [`docs/testinstruktion.md`](docs/testinstruktion.md) - how a tester sets up a phone or laptop
- [`docs/ap-modeller/`](docs/ap-modeller/) - how other access point models are configured
  against the amproam RADIUS servers; contributions welcome

## Access point evaluation (English)

- [`ap-utvardering/`](ap-utvardering/) - pre-study of access point models
  (`AMPROAM-preliminary-study.pdf`, 16 December 2026) and the offline Python toolkit v0.2.0:
  hardware list (`data/hardware.json`, `data/hardware-v0.2.0.csv`), OpenWrt configuration
  previews, lab test plan. The pre-study describes the first design (guest SSID, VLANs,
  accounting, gateway firewall); v0.2.0 follows the current requirements, see its `CHANGELOG.md`.

## License

GPL-3.0, see [LICENSE](LICENSE).

## Known quirk

The Raspberry Pi built-in Wi-Fi (brcmfmac) sets the pre-authentication flag in its beacons.
hostapd must announce the same in the 4-way handshake, or clients disconnect right after a
successful login ("IE in 3/4 msg does not match", reason 17). The playbook sets `rsn_preauth=1`
automatically for that driver.
