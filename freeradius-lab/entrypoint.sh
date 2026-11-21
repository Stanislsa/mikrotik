#!/bin/sh
set -eu
umask 077
runtime=/run/freeradius/raddb
mkdir -p "$runtime"
tar -C /etc/raddb --exclude=certs -cf - . | tar -C "$runtime" -xf -
rm -f "$runtime/mods-enabled/eap" "$runtime/mods-enabled/mschap" "$runtime/mods-enabled/ntlm_auth" "$runtime/sites-enabled/inner-tunnel"
api_token=$(cat /run/secrets/freeradius_api_token)
radius_secret=$(cat /run/secrets/radius_shared_secret)
client_ip="${RADIUS_LAB_CLIENT_IP:-127.0.0.1}"
case "$api_token" in *[!A-Za-z0-9_-]*|"") echo "invalid FreeRADIUS API token file" >&2; exit 1;; esac
case "$radius_secret" in *[!A-Za-z0-9_-]*|"") echo "invalid RADIUS client secret file" >&2; exit 1;; esac
case "$client_ip" in 127.0.0.1|::1|192.168.88.1) ;; *) echo "lab client is restricted to loopback and MikroTik for this profile" >&2; exit 1;; esac
cat > "$runtime/clients.conf" <<EOF
client radius_lab_localhost {
    ipaddr = 127.0.0.1
    secret = "$radius_secret"
    proto = udp
}

client mikrotik {
    ipaddr = 192.168.88.1
    secret = "$radius_secret"
    proto = udp
    shortname = mikrotik
}
EOF
cat > "$runtime/mods-available/rest" <<EOF
rest {
    authorize {
        tls {
            ca_info_file = /run/secrets/radius_api_ca
            check_cert = yes
            check_cert_cn = yes
        }

        uri = "https://radius-api:8443/api/internal/radius/authenticate"
        method = 'post'
        body = 'post'
        timeout = 2.0
        header {
            Authorization = "Bearer $api_token"
        }
    }

    accounting {
        tls {
            ca_info_file = /run/secrets/radius_api_ca
            check_cert = yes
            check_cert_cn = yes
        }

        uri = "https://radius-api:8443/api/internal/radius/accounting"
        method = 'post'
        body = 'post'
        timeout = 2.0
        header {
            Authorization = "Bearer $api_token"
        }
    }
}
EOF
ln -sf ../mods-available/rest "$runtime/mods-enabled/rest"
cat > "$runtime/sites-available/default" <<EOF
server default {
    listen {
        type = auth
        ipaddr = *
        port = 1812
    }

    listen {
        type = acct
        ipaddr = *
        port = 1813
    }

    authorize {
        update control {
            &REST-HTTP-Header := "Authorization: Bearer $api_token"
        }
        rest
    }

    authenticate {
        Auth-Type Accept {
            ok
        }
    }

    accounting {
        update control {
            &REST-HTTP-Header := "Authorization: Bearer $api_token"
        }
        rest
    }
}
EOF
if ! /usr/sbin/freeradius -XC -d "$runtime" >/run/freeradius/config-check.log 2>&1; then
    echo "FreeRADIUS 3.2.10 configuration check failed (credentials redacted):" >&2
    sed -e "s/$api_token/[REDACTED]/g" -e "s/$radius_secret/[REDACTED]/g" /run/freeradius/config-check.log | tail -80 >&2
    exit 1
fi
if [ "${RADIUS_CONFIG_CHECK_ONLY:-0}" = "1" ]; then
    echo "FreeRADIUS 3.2.10 configuration syntax is valid."
    exit 0
fi
exec /usr/sbin/freeradius -f -d "$runtime"
