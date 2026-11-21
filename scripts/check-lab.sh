#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
ENV_FILE="$ROOT/.secrets/radius-lab.env"
if [[ ! -f "$ENV_FILE" ]]; then echo "Lab env file missing." >&2; exit 2; fi
cd "$ROOT"
docker compose --project-name controle-acces-phase4-lab --profile radius-lab --env-file "$ENV_FILE" config -q
docker compose --project-name controle-acces-phase4-lab --profile radius-lab --env-file "$ENV_FILE" ps
