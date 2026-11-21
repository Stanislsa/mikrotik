#!/bin/bash
cd /home/adriano/projets/controle-acces-mikrotik

echo "=== Secrets RADIUS ==="
ls -la .secrets/

echo -e "\n=== Vérification existence des secrets ==="
for file in freeradius_api_token radius_shared_secret radius-api.crt radius-api.key radius-api-ca.crt; do
  if [ -f ".secrets/$file" ]; then
    echo "✓ $file présent"
  else
    echo "✗ $file absent"
  fi
done
