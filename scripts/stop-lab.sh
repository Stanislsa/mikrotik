#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
ENV_FILE="$ROOT/.secrets/radius-lab.env"
if [[ ! -f "$ENV_FILE" ]]; then echo "Lab env file missing; no services stopped." >&2; exit 2; fi
cd "$ROOT"
# stop preserves the PostgreSQL named volume; never use down -v here.
exec docker compose --project-name controle-acces-phase4-lab --profile radius-lab --env-file "$ENV_FILE" stop
