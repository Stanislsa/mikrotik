#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "$0")/.." && pwd)"
cd "$ROOT"
if [[ ! -x .venv/bin/pytest ]]; then echo "Project venv missing; activate it first." >&2; exit 2; fi
PYTHONPATH="$ROOT:$(printenv PYTHONPATH 2>/dev/null || true)" .venv/bin/pytest -q
if [[ -f .secrets/radius-lab.env ]]; then
  docker compose --project-name controle-acces-phase4-lab --profile radius-lab --env-file .secrets/radius-lab.env config -q
  docker compose --project-name controle-acces-phase4-lab --profile radius-lab --env-file .secrets/radius-lab.env ps
else
  echo "Docker lab checks skipped: .secrets/radius-lab.env absent."
fi
echo "No physical RouterOS tests are run."
