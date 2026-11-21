#!/bin/sh
set -eu
umask 077
secret_dir="$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)/.secrets"
mkdir -p "$secret_dir"
chmod 0700 "$secret_dir"
required="freeradius_api_token radius_shared_secret radius-api-ca.key radius-api-ca.crt radius-api.key radius-api.crt radius-lab.env"
all_present=true
for name in $required; do
    [ -f "$secret_dir/$name" ] || all_present=false
done
if [ "$all_present" = true ]; then
    openssl verify -CAfile "$secret_dir/radius-api-ca.crt" "$secret_dir/radius-api.crt" >/dev/null
    echo "Existing lab secrets and certificate verified; no files were overwritten."
    exit 0
fi
for name in $required; do
    if [ -e "$secret_dir/$name" ]; then
        echo "Partial secret set exists; refusing to overwrite any file." >&2
        exit 1
    fi
done

openssl rand -hex 32 > "$secret_dir/freeradius_api_token"
openssl rand -hex 32 > "$secret_dir/radius_shared_secret"
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out "$secret_dir/radius-api-ca.key" 2>/dev/null
openssl req -x509 -new -sha256 -days 1825 -key "$secret_dir/radius-api-ca.key"     -subj "/CN=Controle Acces Lab CA" -out "$secret_dir/radius-api-ca.crt"
openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:3072 -out "$secret_dir/radius-api.key" 2>/dev/null
openssl req -new -key "$secret_dir/radius-api.key"     -subj "/CN=radius-api" -out "$secret_dir/radius-api.csr"
cat > "$secret_dir/radius-api.ext" <<'EOF'
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature,keyEncipherment
extendedKeyUsage=serverAuth
subjectAltName=DNS:radius-api
EOF
openssl x509 -req -in "$secret_dir/radius-api.csr"     -CA "$secret_dir/radius-api-ca.crt" -CAkey "$secret_dir/radius-api-ca.key"     -CAcreateserial -out "$secret_dir/radius-api.crt" -days 397 -sha256     -extfile "$secret_dir/radius-api.ext" >/dev/null 2>&1
chmod 0600 "$secret_dir/radius-api-ca.key"
chmod 0444 "$secret_dir/freeradius_api_token" "$secret_dir/radius_shared_secret"     "$secret_dir/radius-api-ca.crt" "$secret_dir/radius-api.crt" "$secret_dir/radius-api.key"
chmod 0600 "$secret_dir/radius-api.csr" "$secret_dir/radius-api.ext" "$secret_dir/radius-api-ca.srl"
admin_password=$(openssl rand -hex 32)
app_password=$(openssl rand -hex 32)
migrator_password=$(openssl rand -hex 32)
secret_key=$(openssl rand -hex 48)
cat > "$secret_dir/radius-lab.env" <<EOF
APP_ENV=test
SECRET_KEY=$secret_key
POSTGRES_ADMIN_USER=phase4_admin
POSTGRES_ADMIN_PASSWORD=$admin_password
APP_DB_USER=phase4_app
APP_DB_PASSWORD=$app_password
MIGRATION_DB_USER=phase4_migrator
MIGRATION_DB_PASSWORD=$migrator_password
DATABASE_URL=postgresql+psycopg://phase4_app:$app_password@db/access_control
MIGRATION_DATABASE_URL=postgresql+psycopg://phase4_migrator:$migrator_password@db/access_control
FREERADIUS_API_TOKEN_FILE_SOURCE=./.secrets/freeradius_api_token
RADIUS_SHARED_SECRET_FILE_SOURCE=./.secrets/radius_shared_secret
RADIUS_API_CERT_FILE_SOURCE=./.secrets/radius-api.crt
RADIUS_API_KEY_FILE_SOURCE=./.secrets/radius-api.key
RADIUS_API_CA_FILE_SOURCE=./.secrets/radius-api-ca.crt
RADIUS_LAB_CLIENT_IP=127.0.0.1
EOF
chmod 0600 "$secret_dir/radius-lab.env"
openssl verify -CAfile "$secret_dir/radius-api-ca.crt" "$secret_dir/radius-api.crt" >/dev/null
openssl x509 -in "$secret_dir/radius-api.crt" -noout -checkhost radius-api >/dev/null
echo "Local lab credentials and CA-signed radius-api certificate generated and verified."
