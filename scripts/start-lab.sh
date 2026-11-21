#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
ENV_FILE="$ROOT/.secrets/radius-lab.env"
if [[ ! -f "$ENV_FILE" ]]; then echo "Missing .secrets/radius-lab.env; generate lab secrets first." >&2; exit 2; fi
docker info >/dev/null 2>&1 || { echo "Docker daemon is not reachable." >&2; exit 3; }
cd "$ROOT"
docker compose --project-name controle-acces-phase4-lab --profile radius-lab --env-file "$ENV_FILE" config -q
exec docker compose --project-name controle-acces-phase4-lab --profile radius-lab --env-file "$ENV_FILE" up --build -d
