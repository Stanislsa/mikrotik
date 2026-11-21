#!/bin/bash
cd /home/adriano/projets/controle-acces-mikrotik

python3 - <<'PY'
from pathlib import Path

path = Path(".env")

if not path.exists():
    print("Fichier .env introuvable")
else:
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)

        if any(word in key.upper() for word in ("PASSWORD", "SECRET", "TOKEN")):
            value = "[MASQUÉ]"
        elif key.upper() in ("DATABASE_URL", "SQLALCHEMY_DATABASE_URI"):
            value = "[URL MASQUÉE — vérifier séparément]"
        print(f"{key}={value}")
PY
