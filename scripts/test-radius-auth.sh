#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
RADIUS_TEST_USER="${RADIUS_TEST_USER:-}"
if [[ ! "$RADIUS_TEST_USER" =~ ^lab-[A-Za-z0-9._-]+$ ]]; then echo "Set RADIUS_TEST_USER to a synthetic lab- account." >&2; exit 2; fi
if [[ ! -t 0 ]]; then echo "Run interactively so the password is not echoed or saved." >&2; exit 2; fi
CONTAINER=controle-acces-phase4-lab-freeradius-1
docker inspect "$CONTAINER" >/dev/null 2>&1 || { echo "Phase 4 FreeRADIUS container not found." >&2; exit 2; }
read -r -s -p "Synthetic lab password: " password; printf '\n'
[[ "$password" =~ ^[A-Za-z0-9._~-]{12,128}$ ]] || { unset password; echo "Use 12-128 characters from the lab-safe character set." >&2; exit 2; }
sid="phase5-lab-$(date -u +%Y%m%dT%H%M%SZ)-$$"
set +e
response="$(printf 'User-Name = "%s"\nUser-Password = "%s"\nNAS-Identifier = "phase5-lab"\nCalling-Station-Id = "02:00:00:00:05:01"\nCalled-Station-Id = "phase5-lab-ssid"\nAcct-Session-Id = "%s"\n' "$RADIUS_TEST_USER" "$password" "$sid" | docker exec -i "$CONTAINER" sh -c 's=$(cat /run/secrets/radius_shared_secret); exec radclient -r 1 -t 4 127.0.0.1:1812 auth "$s"' 2>&1)"
rc=$?
set -e
unset password
if [[ $rc -ne 0 || "$response" != *"Access-Accept"* ]]; then
  echo "No Access-Accept. Check only synthetic account status/schedule; avoid packet debug logs." >&2; exit 1
fi
install -d -m 700 "$ROOT/.secrets"
printf '%s\n%s\n' "$RADIUS_TEST_USER" "$sid" > "$ROOT/.secrets/phase5-radius-session"
chmod 600 "$ROOT/.secrets/phase5-radius-session"
unset response rc
echo "Synthetic PAP accepted; session reference stored privately for accounting test."
