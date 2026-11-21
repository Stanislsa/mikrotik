#!/bin/bash
# Script pour les tests PostgreSQL sur une base jetable et isolée.
# Utilise docker-compose.test.yml avec le projet ca_pgtest.
# Ne touche PAS à la base de développement (controle-acces-mikrotik-*).

set -e

cd "$(dirname "$0")/.."

# Nettoyage en cas d'échec (uniquement le projet ca_pgtest)
cleanup() {
    rc=$?
    if [ "$rc" -ne 0 ]; then
        echo "=== ÉCHEC (code $rc) : NETTOYAGE DU PROJET ca_pgtest UNIQUEMENT ==="
        docker compose -f docker-compose.test.yml -p ca_pgtest down 2>/dev/null || true
    fi
}
trap cleanup EXIT

PGTEST_USER="${PGTEST_USER:-test_user}"
PGTEST_PASSWORD="${PGTEST_PASSWORD:-test_password_change_me}"
PGTEST_PORT="${PGTEST_PORT:-55432}"

echo "=== DÉMARRAGE DE LA BASE JETABLE ==="
docker compose -f docker-compose.test.yml -p ca_pgtest up -d --wait

echo "=== BASE PRÊTE ==="
docker compose -f docker-compose.test.yml -p ca_pgtest ps

echo ""
echo "=== URL DE CONNEXION ==="
echo "TEST_DATABASE_URL=postgresql+psycopg://\${PGTEST_USER}:\${PGTEST_PASSWORD}@127.0.0.1:\${PGTEST_PORT}/access_control_test"
echo ""
echo "Pour exécuter les tests PostgreSQL :"
echo "  export PGTEST_USER=$PGTEST_USER"
echo "  export PGTEST_PASSWORD=$PGTEST_PASSWORD"
echo "  export PGTEST_PORT=$PGTEST_PORT"
echo "  export TEST_DATABASE_URL=postgresql+psycopg://\${PGTEST_USER}:\${PGTEST_PASSWORD}@127.0.0.1:\${PGTEST_PORT}/access_control_test"
echo "  source .venv/bin/activate"
echo "  pytest tests/test_postgres_academic.py -v"
echo ""
echo "Pour détruire la base jetable :"
echo "  docker compose -f docker-compose.test.yml -p ca_pgtest down"
