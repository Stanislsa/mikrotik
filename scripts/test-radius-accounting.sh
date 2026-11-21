#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
state="$ROOT/.secrets/phase5-radius-session"
[[ -r "$state" ]] || { echo "Run test-radius-auth.sh successfully first." >&2; exit 2; }
mapfile -t values < "$state"
user="${values[0]:-}"; sid="${values[1]:-}"
[[ "$user" =~ ^lab-[A-Za-z0-9._-]+$ && "$sid" =~ ^phase5-lab-[A-Za-z0-9TZ-]+-[0-9]+$ ]] || { echo "Invalid synthetic test state." >&2; exit 2; }
container=controle-acces-phase4-lab-freeradius-1
docker inspect "$container" >/dev/null 2>&1 || { echo "Phase 4 FreeRADIUS container not found." >&2; exit 2; }
send_event() {
  local status="$1" seconds="$2" input="$3" output="$4" timestamp payload response rc
  timestamp="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
  payload="$(mktemp)"; chmod 600 "$payload"
  printf 'User-Name = "%s"\nNAS-Identifier = "phase5-lab"\nNAS-IP-Address = 127.0.0.1\nAcct-Session-Id = "%s"\nAcct-Status-Type = "%s"\nEvent-Timestamp = "%s"\nAcct-Session-Time = %s\nAcct-Input-Octets = %s\nAcct-Output-Octets = %s\nCalling-Station-Id = "02:00:00:00:05:01"\n' "$user" "$sid" "$status" "$timestamp" "$seconds" "$input" "$output" > "$payload"
  for attempt in 1 2; do
    set +e
    response="$(docker exec -i "$container" sh -c 's=$(cat /run/secrets/radius_shared_secret); exec radclient -r 1 -t 4 127.0.0.1:1813 acct "$s"' < "$payload" 2>&1)"
    rc=$?
    set -e
    if [[ $rc -ne 0 || "$response" != *"Accounting-Response"* ]]; then rm -f "$payload"; echo "$status did not receive Accounting-Response." >&2; return 1; fi
  done
  rm -f "$payload"
  echo "$status and exact duplicate: Accounting-Response."
}
send_event Start 0 0 0
send_event Interim-Update 60 1024 2048
send_event Stop 60 1024 2048
echo "Verify one closed synthetic session and one DB event per distinct accounting packet."
