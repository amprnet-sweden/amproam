#!/bin/bash
# amproam: personal client certificate for a phone/laptop, named after the user's amprid username.
# Run as root on the RADIUS server that holds the CA:
#   sudo bash amproam-user-cert.sh <amprid username>      e.g.  sa0bxi@ab.amprid.se
# Always issue on the SAME server: ca.srl (the serial counter) is not shared between the servers.
# CA folder: /root/amproam-ca (made by amproam-ca.sh). Another CA, e.g. the old test CA:
#   sudo AMPROAM_CA=/root/amproam-test-ca bash amproam-user-cert.sh <amprid username>
#
# Creates in <CA>/users/<username>/ (root only):
#   <username>.p12    client certificate + private key, protected by a random password
#                     (3DES/SHA1 so that older Android, iOS and Windows can import it)
#   p12-password      that password (never printed by this script)
#   <username>.pem    the certificate alone (no key) - amproam-crl revoke <username> reads it
#   ca.crt            the CA certificate (DER) - devices must trust it
#   ca.pem            the same in PEM format
# The certificate name (CN) and its e-mail field (SAN) are both the full username - this is the
# identity the device sends when it logs in. Valid 1 year.
# The unprotected private key is deleted once it is inside the .p12.
# Then: sudo python3 amproam-profiles.py <username>   (profiles for iPhone/iPad/Mac and Windows)

set -euo pipefail
trap 'rc=$?; [ $rc -eq 0 ] || echo FAILED' EXIT

ID=${1:?usage: amproam-user-cert.sh <amprid username, e.g. sa0bxi@ab.amprid.se>}
# amprid usernames: lowercase; realm amprid.se or a subrealm of it (e.g. ab.amprid.se)
[[ "$ID" =~ ^[a-z0-9][a-z0-9._-]{0,63}@([a-z0-9-]+\.)*amprid\.se$ ]] || {
  echo "Username must look like name@ab.amprid.se (lowercase letters, digits . _ - and an amprid.se realm)"
  exit 1
}
CA=${AMPROAM_CA:-/root/amproam-ca}
U=$CA/users/$ID
DAYS=365
ORG="AMPRNet Sverige"

[ "$(id -u)" -eq 0 ] || { echo "Run with sudo"; exit 1; }
[ -r "$CA/ca.key" ] && [ -r "$CA/ca.pem" ] && [ -r "$CA/ca.srl" ] || { echo "No CA in $CA - run amproam-ca.sh first"; exit 1; }
[ -e "$U" ] && { echo "$U already exists - stopping so nothing is overwritten"; exit 1; }

umask 077
mkdir -p "$U"
cd "$U"

cat > ext.cnf <<EOF
[ v3_client ]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature,keyEncipherment
extendedKeyUsage = clientAuth
subjectAltName = email:$ID
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer
EOF

openssl req -new -newkey rsa:2048 -nodes -keyout "$ID.key" -out "$ID.csr" \
  -subj "/C=SE/O=$ORG/CN=$ID" 2>/dev/null
openssl x509 -req -in "$ID.csr" -CA "$CA/ca.pem" -CAkey "$CA/ca.key" -CAserial "$CA/ca.srl" \
  -days "$DAYS" -sha256 -extfile ext.cnf -extensions v3_client -out "$ID.pem" 2>/dev/null
openssl verify -CAfile "$CA/ca.pem" -purpose sslclient "$ID.pem"

openssl rand -base64 12 | tr -d '/+=' > p12-password
openssl pkcs12 -export -in "$ID.pem" -inkey "$ID.key" -name "amproam $ID" \
  -certpbe PBE-SHA1-3DES -keypbe PBE-SHA1-3DES -macalg sha1 \
  -passout file:p12-password -out "$ID.p12"
cp "$CA/ca.pem" ca.pem
openssl x509 -in ca.pem -outform DER -out ca.crt
rm -f "$ID.csr" "$ID.key" ext.cnf

echo "--- Created in $U ---"
ls -l "$U"
openssl x509 -in "$ID.pem" -noout -subject -enddate
echo "Identity for the Wi-Fi settings: $ID   Domain: amproam.amprnet.se"
echo "Next: sudo python3 amproam-profiles.py $ID"
echo OK
