#!/bin/bash
# amproam: the production CA (amproamCA) and the RADIUS server certificate.
# Run ONCE as root on the first RADIUS server:  sudo bash amproam-ca.sh
#
# Creates /root/amproam-ca (root only, 700):
#   ca.key, ca.pem      CA "amproamCA" (O=AMPRNet Sverige, C=SE), RSA 4096, SHA-256, 10 years
#   ca.srl              serial counter for the certificates this CA issues
#   server.key/.pem     server certificate for amproam.amprnet.se, RSA 3072, SHA-256, 730 days
#                       (Apple accepts TLS server certificates of at most 825 days)
#   client.key/.pem     check-only client certificate for radius.yml's post-run checks (730 days)
#   amproam-radius-bundle.tar
#                       ca.pem, server.pem/.key, client.pem/.key in the layout radius.yml expects
#                       (tar entries amproam-radius-bundle/<file>)
# FreeRADIUS is NOT touched: radius.yml installs the bundle and uses this CA for the CRL.
# Prints no keys. Ends with OK or FAILED.
#
# Overrides (tests only): AMPROAM_CA_DIR (default /root/amproam-ca), AMPROAM_TEST=1 (run as non-root)

set -euo pipefail
trap 'rc=$?; [ $rc -eq 0 ] || echo FAILED' EXIT

D=${AMPROAM_CA_DIR:-/root/amproam-ca}
SERVER_NAME=amproam.amprnet.se
CHECK_ID=amproam-check@amprnet.se         # identity of the check-only client certificate
CA_SUBJ="/C=SE/O=AMPRNet Sverige/CN=amproamCA"
CA_DAYS=3650
SERVER_DAYS=730
CA_BITS=4096
SERVER_BITS=3072

[ "$(id -u)" -eq 0 ] || [ -n "${AMPROAM_TEST:-}" ] || { echo "Run with sudo"; exit 1; }
[ -e "$D" ] && { echo "$D already exists - stopping so nothing is overwritten"; exit 1; }

umask 077
mkdir -p "$D"
cd "$D"

cat > openssl.cnf <<EOF
[ req ]
distinguished_name = dn
prompt = no
[ dn ]
CN = placeholder
[ v3_ca ]
basicConstraints = critical,CA:TRUE,pathlen:0
keyUsage = critical,keyCertSign,cRLSign
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid:always
[ v3_server ]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature,keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = DNS:$SERVER_NAME
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer
[ v3_client ]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature,keyEncipherment
extendedKeyUsage = clientAuth
subjectAltName = email:$CHECK_ID
subjectKeyIdentifier = hash
authorityKeyIdentifier = keyid,issuer
EOF

# CA
openssl req -x509 -new -config openssl.cnf -extensions v3_ca -sha256 \
  -newkey rsa:$CA_BITS -nodes -keyout ca.key -out ca.pem -days $CA_DAYS -subj "$CA_SUBJ" 2>/dev/null

# Server certificate (random first serial; later certificates count up from ca.srl)
openssl req -new -config openssl.cnf -newkey rsa:$SERVER_BITS -nodes \
  -keyout server.key -out server.csr -subj "/C=SE/O=AMPRNet Sverige/CN=$SERVER_NAME" 2>/dev/null
openssl x509 -req -in server.csr -CA ca.pem -CAkey ca.key -CAcreateserial -CAserial ca.srl \
  -days $SERVER_DAYS -sha256 -extfile openssl.cnf -extensions v3_server -out server.pem 2>/dev/null

# Check-only client certificate
openssl req -new -config openssl.cnf -newkey rsa:2048 -nodes \
  -keyout client.key -out client.csr -subj "/C=SE/O=AMPRNet Sverige/CN=$CHECK_ID" 2>/dev/null
openssl x509 -req -in client.csr -CA ca.pem -CAkey ca.key -CAserial ca.srl \
  -days $SERVER_DAYS -sha256 -extfile openssl.cnf -extensions v3_client -out client.pem 2>/dev/null
rm -f server.csr client.csr

# Checks: chain, purpose, name, key sizes, hash, validity (texts captured first: no grep -q in pipes)
openssl verify -CAfile ca.pem -purpose sslserver server.pem >/dev/null
openssl verify -CAfile ca.pem -purpose sslclient client.pem >/dev/null
check() { [ "$1" = yes ] || { echo "Check failed: $2"; exit 1; }; }
t_ca=$(openssl x509 -in ca.pem -noout -text)
t_srv=$(openssl x509 -in server.pem -noout -text)
t_cli=$(openssl x509 -in client.pem -noout -text)
host=$(openssl x509 -in server.pem -noout -checkhost "$SERVER_NAME" 2>&1 || true)
check "$([[ $host == *"does match"* ]] && echo yes)" "server name $SERVER_NAME"
check "$([[ $t_ca == *"Public-Key: ($CA_BITS bit)"* ]] && echo yes)" "CA key $CA_BITS bit"
check "$([[ $t_srv == *"Public-Key: ($SERVER_BITS bit)"* ]] && echo yes)" "server key $SERVER_BITS bit"
for t in "$t_ca" "$t_srv" "$t_cli"; do
  check "$([[ $t == *"Signature Algorithm: sha256WithRSAEncryption"* ]] && echo yes)" "SHA-256 signature"
done
check "$([[ $t_srv == *"TLS Web Server Authentication"* ]] && echo yes)" "server EKU serverAuth"
check "$([[ $t_srv == *"DNS:$SERVER_NAME"* ]] && echo yes)" "server SAN DNS:$SERVER_NAME"
check "$(openssl x509 -in server.pem -noout -checkend $(( (SERVER_DAYS - 1) * 86400 )) >/dev/null && echo yes)" "server valid $SERVER_DAYS days"
check "$(openssl x509 -in server.pem -noout -checkend $(( 825 * 86400 )) >/dev/null || echo yes)" "server at most 825 days (Apple)"
check "$(openssl x509 -in ca.pem -noout -checkend $(( (CA_DAYS - 1) * 86400 )) >/dev/null && echo yes)" "CA valid $CA_DAYS days"

# Bundle for radius.yml
mkdir amproam-radius-bundle
cp ca.pem server.pem server.key client.pem client.key amproam-radius-bundle/
tar -cf amproam-radius-bundle.tar amproam-radius-bundle
rm -rf amproam-radius-bundle
chmod 600 ./*

echo "--- Created in $D ---"
for c in ca server client; do
  printf '%-7s ' "$c:"; openssl x509 -in $c.pem -noout -subject -enddate | tr '\n' ' '; echo
done
echo "CA SHA-1 fingerprint (for the Windows guide): $(openssl x509 -in ca.pem -noout -fingerprint -sha1 | cut -d= -f2 | tr -d :)"
echo "SHA-256 of the bundle (to compare after copying): $(sha256sum amproam-radius-bundle.tar | cut -d' ' -f1)"
echo OK
