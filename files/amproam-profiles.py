#!/usr/bin/env python3
"""amproam: ready-made Wi-Fi profiles for Apple devices and Windows.

Run as root on the server that holds the CA, AFTER amproam-user-cert.sh:
    sudo python3 amproam-profiles.py <name>

Reads   <CA>/users/<name>/<name>.p12 and ca.pem   (CA = /root/amproam-test-ca, or $AMPROAM_CA)
Writes  in the same folder:
  amproam-<name>.mobileconfig  iPhone, iPad and Mac. Contains the CA, the user's .p12 and the
                               Wi-Fi settings. The .p12 password is NOT in the file: the device asks
                               for it during installation.
  amproam.xml                  Windows WLAN profile (same for every user, no secrets):
                               netsh wlan add profile filename="amproam.xml" user=current

Sources for the settings:
  Apple:     github.com/apple/device-management (mdm/profiles: TopLevel, CommonPayloadKeys,
             com.apple.wifi.managed, com.apple.security.pkcs12, com.apple.security.root)
  Microsoft: learn.microsoft.com WLAN_profile schema + "WPA2-Enterprise with TLS profile sample" +
             EapTlsConnectionPropertiesV1 schema; namespaces and thumbprint format as in the
             eduroam CAT installer generator (github.com/GEANT/CAT devices/ms).
Prints no secrets.
"""
import hashlib
import os
import plistlib
import re
import ssl
import sys
import uuid

SSID = "amproam"
SERVER_NAME = "amproam.amprnet.se"   # CN and SAN of the RADIUS server certificate
REALM = "amproam.test"               # placeholder until the realm is decided (same as amproam-user-cert.sh)
ORG = "AMPRNet Sweden"
ID_PREFIX = "se.amprnet.amproam"


def fail(msg):
    print(msg)
    print("FAILED")
    sys.exit(1)


def apple_profile(name, ca_der, p12):
    ident = f"{name}@{REALM}"
    base = f"{ID_PREFIX}.{name}"
    ca_uuid, cert_uuid, wifi_uuid = (str(uuid.uuid4()).upper() for _ in range(3))
    ca_payload = {
        "PayloadType": "com.apple.security.root",
        "PayloadVersion": 1,
        "PayloadIdentifier": f"{base}.ca",
        "PayloadUUID": ca_uuid,
        "PayloadDisplayName": "amproam CA",
        "PayloadCertificateFileName": "ca.crt",
        "PayloadContent": ca_der,
    }
    cert_payload = {
        "PayloadType": "com.apple.security.pkcs12",
        "PayloadVersion": 1,
        "PayloadIdentifier": f"{base}.cert",
        "PayloadUUID": cert_uuid,
        "PayloadDisplayName": f"amproam {name}",
        "PayloadCertificateFileName": f"{name}.p12",
        "PayloadContent": p12,
        # No "Password" key: the device asks for it during installation (Apple's recommendation).
    }
    wifi_payload = {
        "PayloadType": "com.apple.wifi.managed",
        "PayloadVersion": 1,
        "PayloadIdentifier": f"{base}.wifi",
        "PayloadUUID": wifi_uuid,
        "PayloadDisplayName": f"Wi-Fi {SSID}",
        "SSID_STR": SSID,
        "HIDDEN_NETWORK": False,
        "AutoJoin": True,
        "EncryptionType": "WPA2",
        "PayloadCertificateUUID": cert_uuid,
        "EAPClientConfiguration": {
            "AcceptEAPTypes": [13],                    # 13 = EAP-TLS
            "UserName": ident,
            "TLSTrustedServerNames": [SERVER_NAME],
            "PayloadCertificateAnchorUUID": [ca_uuid],
        },
    }
    return {
        "PayloadType": "Configuration",
        "PayloadVersion": 1,
        "PayloadIdentifier": base,
        "PayloadUUID": str(uuid.uuid4()).upper(),
        "PayloadDisplayName": "amproam",
        "PayloadOrganization": ORG,
        "PayloadDescription": f"Wi-Fi amproam (EAP-TLS) for {ident}. "
                              "Asks for the certificate password during installation.",
        "PayloadContent": [ca_payload, cert_payload, wifi_payload],
    }


def windows_profile(ca_sha1):
    return f"""<?xml version="1.0"?>
<WLANProfile xmlns="http://www.microsoft.com/networking/WLAN/profile/v1">
  <name>{SSID}</name>
  <SSIDConfig>
    <SSID>
      <name>{SSID}</name>
    </SSID>
  </SSIDConfig>
  <connectionType>ESS</connectionType>
  <connectionMode>auto</connectionMode>
  <autoSwitch>false</autoSwitch>
  <MSM>
    <security>
      <authEncryption>
        <authentication>WPA2</authentication>
        <encryption>AES</encryption>
        <useOneX>true</useOneX>
      </authEncryption>
      <OneX xmlns="http://www.microsoft.com/networking/OneX/v1">
        <cacheUserData>true</cacheUserData>
        <authMode>user</authMode>
        <EAPConfig>
          <EapHostConfig xmlns="http://www.microsoft.com/provisioning/EapHostConfig">
            <EapMethod>
              <Type xmlns="http://www.microsoft.com/provisioning/EapCommon">13</Type>
              <VendorId xmlns="http://www.microsoft.com/provisioning/EapCommon">0</VendorId>
              <VendorType xmlns="http://www.microsoft.com/provisioning/EapCommon">0</VendorType>
              <AuthorId xmlns="http://www.microsoft.com/provisioning/EapCommon">0</AuthorId>
            </EapMethod>
            <Config xmlns="http://www.microsoft.com/provisioning/EapHostConfig">
              <Eap xmlns="http://www.microsoft.com/provisioning/BaseEapConnectionPropertiesV1">
                <Type>13</Type>
                <EapType xmlns="http://www.microsoft.com/provisioning/EapTlsConnectionPropertiesV1">
                  <CredentialsSource>
                    <CertificateStore/>
                  </CredentialsSource>
                  <ServerValidation>
                    <DisableUserPromptForServerValidation>true</DisableUserPromptForServerValidation>
                    <ServerNames>{SERVER_NAME}</ServerNames>
                    <TrustedRootCA>{ca_sha1}</TrustedRootCA>
                  </ServerValidation>
                  <DifferentUsername>false</DifferentUsername>
                </EapType>
              </Eap>
            </Config>
          </EapHostConfig>
        </EAPConfig>
      </OneX>
    </security>
  </MSM>
</WLANProfile>
"""


def main():
    if len(sys.argv) != 2:
        fail("usage: amproam-profiles.py <name>")
    name = sys.argv[1]
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name):
        fail("Name: lowercase letters, digits and - only")
    ca_dir = os.environ.get("AMPROAM_CA", "/root/amproam-test-ca")
    udir = os.path.join(ca_dir, "users", name)
    p12_path = os.path.join(udir, f"{name}.p12")
    ca_path = os.path.join(udir, "ca.pem")
    for p in (p12_path, ca_path):
        if not os.path.isfile(p):
            fail(f"Missing {p} - run amproam-user-cert.sh {name} first")

    with open(ca_path) as f:
        ca_der = ssl.PEM_cert_to_DER_cert(f.read())
    with open(p12_path, "rb") as f:
        p12 = f.read()
    ca_sha1 = hashlib.sha1(ca_der).hexdigest()

    os.umask(0o077)
    mc = os.path.join(udir, f"amproam-{name}.mobileconfig")
    with open(mc, "wb") as f:
        plistlib.dump(apple_profile(name, ca_der, p12), f, fmt=plistlib.FMT_XML, sort_keys=False)
    xml = os.path.join(udir, "amproam.xml")
    with open(xml, "w") as f:
        f.write(windows_profile(ca_sha1))

    print(f"Created in {udir}:")
    print(f"  amproam-{name}.mobileconfig   (iPhone, iPad, Mac - asks for the .p12 password)")
    print("  amproam.xml                    (Windows)")
    print("CA SHA-1 fingerprint (for the Windows guide): " + ca_sha1.upper())
    print("OK")


if __name__ == "__main__":
    main()
