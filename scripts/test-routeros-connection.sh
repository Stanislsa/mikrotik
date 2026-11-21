#!/usr/bin/env bash
set -euo pipefail
if [[ -z "${ROUTEROS_HOST:-}" || -z "${ROUTEROS_USERNAME:-}" || -z "${ROUTEROS_CA_FILE:-}" ]]; then
  echo "Set ROUTEROS_HOST, ROUTEROS_USERNAME and ROUTEROS_CA_FILE from the device audit." >&2; exit 2
fi
ROUTEROS_PORT="${ROUTEROS_PORT:-443}"
[[ "$ROUTEROS_HOST" =~ ^[A-Za-z0-9.-]+$ ]] || { echo "ROUTEROS_HOST must be DNS or IPv4." >&2; exit 2; }
[[ -r "$ROUTEROS_CA_FILE" ]] || { echo "RouterOS CA file is unreadable." >&2; exit 2; }
[[ -t 0 ]] || { echo "Run interactively; curl will prompt for the password." >&2; exit 2; }
command -v curl >/dev/null || { echo "curl is required." >&2; exit 2; }
code="$(curl --silent --show-error --fail --connect-timeout 3 --max-time 5 --cacert "$ROUTEROS_CA_FILE" --user "$ROUTEROS_USERNAME" --output /dev/null --write-out '%{http_code}' "https://$ROUTEROS_HOST:$ROUTEROS_PORT/rest/system/resource")" || { echo "Read-only HTTPS request failed; check route, service and certificate." >&2; exit 1; }
[[ "$code" == 200 ]] || { echo "Unexpected HTTP status: $code" >&2; exit 1; }
echo "Read-only RouterOS REST health check: HTTP 200."
