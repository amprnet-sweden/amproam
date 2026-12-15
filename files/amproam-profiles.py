#!/usr/bin/env python3
"""amproam: ready-made Wi-Fi profiles for Apple devices and Windows.

Run as root on the server that holds the CA, AFTER amproam-user-cert.sh:
    sudo python3 amproam-profiles.py <amprid username> <device>   e.g.  sa0bxi@ab.amprid.se laptop
    (without <device>: an older single certificate in <CA>/users/<username>/)

Reads   <CA>/users/<username>/<device>/: <username>.p12, <username>.pem, p12-password and ca.pem
        (CA = /root/amproam-ca; another CA, e.g. the old test CA: sudo AMPROAM_CA=... python3 ...)
        The identity in the profile is taken from the certificate (CN and e-mail field must both
        be the username); the script also checks that the .p12 holds that same certificate and
        that the certificate was issued by ca.pem.
Writes  in the same folder:
  amproam-<username>.mobileconfig  iPhone, iPad and Mac. Contains the CA, the user's .p12 and the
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
import subprocess
import sys
import uuid

SSID = "amproam"
SERVER_NAME = "amproam.amprnet.se"   # CN and SAN of the RADIUS server certificate
ORG = "AMPRNet Sverige"
ID_PREFIX = "se.amprnet.amproam"


def fail(msg):
    print(msg)
    print("FAILED")
    sys.exit(1)


def apple_profile(ident, ca_der, p12, device=None):
    base = f"{ID_PREFIX}." + re.sub(r"[^a-z0-9.-]", "-", ident)   # reverse-DNS style, no @
    if device:
        base += f".{device}"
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
        "PayloadDisplayName": f"amproam {ident}",
        "PayloadCertificateFileName": f"{ident}.p12",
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


def openssl(*args):
    r = subprocess.run(["openssl", *args], capture_output=True, text=True)
    return r.returncode, r.stdout


def cert_identity(pem_path):
    """CN and e-mail addresses (SAN) of the certificate."""
    rc, subj = openssl("x509", "-in", pem_path, "-noout", "-subject", "-nameopt", "multiline")
    if rc != 0:
        fail(f"Cannot read {pem_path}")
    cns = [l.split("=", 1)[1].strip() for l in subj.splitlines() if l.strip().startswith("commonName")]
    rc, emails = openssl("x509", "-in", pem_path, "-noout", "-email")
    return cns, emails.split()


def main():
    if len(sys.argv) not in (2, 3):
        fail("usage: amproam-profiles.py <amprid username> <device>, e.g. sa0bxi@ab.amprid.se laptop")
    ident = sys.argv[1]
    device = sys.argv[2] if len(sys.argv) == 3 else None
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,63}@([a-z0-9-]+\.)*amprid\.se", ident):
        fail("Username must look like name@ab.amprid.se (same as amproam-user-cert.sh)")
    if device is not None and not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,19}", device):
        fail("Device must be a short name: lowercase letters, digits and - (same as amproam-user-cert.sh)")
    ca_dir = os.environ.get("AMPROAM_CA", "/root/amproam-ca")
    udir = os.path.join(ca_dir, "users", ident, *([device] if device else []))
    p12_path = os.path.join(udir, f"{ident}.p12")
    pem_path = os.path.join(udir, f"{ident}.pem")
    pw_path = os.path.join(udir, "p12-password")
    ca_path = os.path.join(udir, "ca.pem")
    for p in (p12_path, pem_path, pw_path, ca_path):
        if not os.path.isfile(p):
            fail(f"Missing {p} - run amproam-user-cert.sh {ident} {device or '<device>'} first")

    # The identity comes from the certificate itself
    cns, emails = cert_identity(pem_path)
    if cns != [ident] or emails != [ident]:
        fail(f"The certificate is not for {ident} (CN {cns}, e-mail {emails})")
    rc, _ = openssl("verify", "-CAfile", ca_path, "-purpose", "sslclient", pem_path)
    if rc != 0:
        fail(f"{pem_path} was not issued by {ca_path} (or has expired)")
    # The .p12 must hold the same certificate (password read from the file, never printed)
    rc, p12_cert = openssl("pkcs12", "-in", p12_path, "-passin", f"file:{pw_path}",
                           "-nokeys", "-clcerts")
    rc2, pem_fp = openssl("x509", "-in", pem_path, "-noout", "-fingerprint", "-sha256")
    if rc != 0 or rc2 != 0 or "BEGIN CERTIFICATE" not in p12_cert:
        fail(f"Cannot open {p12_path} with its p12-password")
    r = subprocess.run(["openssl", "x509", "-noout", "-fingerprint", "-sha256"],
                       input=p12_cert, capture_output=True, text=True)
    if r.returncode != 0 or r.stdout != pem_fp:
        fail(f"{p12_path} does not hold the certificate {pem_path}")

    with open(ca_path) as f:
        ca_der = ssl.PEM_cert_to_DER_cert(f.read())
    with open(p12_path, "rb") as f:
        p12 = f.read()
    ca_sha1 = hashlib.sha1(ca_der).hexdigest()

    os.umask(0o077)
    mc_name = f"amproam-{ident}.mobileconfig"
    with open(os.path.join(udir, mc_name), "wb") as f:
        plistlib.dump(apple_profile(ident, ca_der, p12, device), f, fmt=plistlib.FMT_XML, sort_keys=False)
    with open(os.path.join(udir, "amproam.xml"), "w") as f:
        f.write(windows_profile(ca_sha1))

    print(f"Created in {udir}:")
    print(f"  {mc_name}   (iPhone, iPad, Mac - asks for the .p12 password)")
    print("  amproam.xml   (Windows)")
    print(f"Identity in the profiles: {ident}")
    print("CA SHA-1 fingerprint (for the Windows guide): " + ca_sha1.upper())
    print("OK")


if __name__ == "__main__":
    main()
