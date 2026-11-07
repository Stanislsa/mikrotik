#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"
PYTHON="$ROOT_DIR/.venv/bin/python"
cd "$ROOT_DIR"

if [[ ! -x "$PYTHON" ]]; then
  echo "ERREUR: environnement Python WSL absent à $PYTHON" >&2
  exit 2
fi

echo "Projet: $ROOT_DIR"
echo "Contrôles locaux; aucun conteneur ni équipement réseau ne sera démarré."

"$PYTHON" -B - <<'PY'
import ast
from pathlib import Path

files = [path for folder in ("app", "migrations", "scripts", "tests")
         for path in Path(folder).rglob("*.py")]
for path in files:
    ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
print(f"OK: syntaxe de {len(files)} fichiers Python")
PY

PYTHONDONTWRITEBYTECODE=1 "$PYTHON" scripts/validate_local.py
PYTHONDONTWRITEBYTECODE=1 "$PYTHON" -m pytest -q -p no:cacheprovider
"$PYTHON" -m pip check

if command -v node >/dev/null 2>&1; then
  node --check app/static/admin.js
  node --check app/static/portal.js
  echo "OK: syntaxe JavaScript"
else
  echo "EN ATTENTE: Node.js absent; validation JavaScript non exécutée."
fi

if command -v docker >/dev/null 2>&1; then
  POSTGRES_PASSWORD=compose-validation-only docker compose --env-file .env.example config -q
  echo "OK: configuration Docker Compose (aucun conteneur démarré)"
else
  echo "EN ATTENTE: Docker absent; validation Compose non exécutée."
fi

echo "RÉSULTAT: vérifications locales terminées."
