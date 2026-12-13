#!/bin/bash
# amproam: personal TEST client certificate for a phone/laptop.
# Run as root on the RADIUS server that holds the CA:  sudo bash amproam-user-cert.sh <name>
# Always issue on the SAME server: ca.srl (the serial counter) is not shared between the servers.
#
# Creates in /root/amproam-test-ca/users/<name>/ (root only):
#   <name>.p12        client certificate + private key, protected by a random password
#                     (3DES/SHA1 so that older Android, iOS and Windows can import it)
#   p12-password      that password (never printed by this script)
#   <name>.pem        the certificate alone (no key) - amproam-crl revoke <name> reads it
#   ca.crt            the TEST CA certificate (DER) - devices must trust it
#   ca.pem            the same in PEM format
# The unprotected private key is deleted once it is inside the .p12.
# Then: sudo python3 amproam-profiles.py <name>   (profiles for iPhone/iPad/Mac and Windows)

set -euo pipefail
trap 'rc=$?; [ $rc -eq 0 ] || echo FAILED' EXIT

NAME=${1:?usage: amproam-user-cert.sh <name>}
[[ "$NAME" =~ ^[a-z0-9][a-z0-9-]*$ ]] || { echo "Name: lowercase letters, digits and - only"; exit 1; }
REALM=amproam.test                      # placeholder until the realm is decided
ID="$NAME@$REALM"
CA=/root/amproam-test-ca
U=$CA/users/$NAME

[ "$(id -u)" -eq 0 ] || { echo "Run with sudo"; exit 1; }
[ -r "$CA/ca.key" ] || { echo "No test CA - run amproam-test-ca.sh first"; exit 1; }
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

openssl req -new -newkey rsa:2048 -nodes -keyout "$NAME.key" -out "$NAME.csr" \
  -subj "/C=SE/O=AMPRNet Sweden/CN=$ID" 2>/dev/null
openssl x509 -req -in "$NAME.csr" -CA "$CA/ca.pem" -CAkey "$CA/ca.key" -CAserial "$CA/ca.srl" \
  -days 365 -sha256 -extfile ext.cnf -extensions v3_client -out "$NAME.pem" 2>/dev/null
openssl verify -CAfile "$CA/ca.pem" "$NAME.pem"

openssl rand -base64 12 | tr -d '/+=' > p12-password
openssl pkcs12 -export -in "$NAME.pem" -inkey "$NAME.key" -name "amproam test $NAME" \
  -certpbe PBE-SHA1-3DES -keypbe PBE-SHA1-3DES -macalg sha1 \
  -passout file:p12-password -out "$NAME.p12"
cp "$CA/ca.pem" ca.pem
openssl x509 -in ca.pem -outform DER -out ca.crt
rm -f "$NAME.csr" "$NAME.key" ext.cnf

echo "--- Created in $U ---"
ls -l "$U"
openssl x509 -in "$NAME.pem" -noout -subject -enddate
echo "Identity for the Wi-Fi settings: $ID   Domain: amproam.amprnet.se"
echo "Next: sudo python3 amproam-profiles.py $NAME"
echo OK
