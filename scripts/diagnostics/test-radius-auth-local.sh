#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd -- "$(dirname -- "$0")" && pwd)"
CONTAINER=controle-acces-mikrotik-freeradius-1

echo "=== Test d'authentification RADIUS ==="

# Vérifier que le conteneur existe
docker inspect "$CONTAINER" >/dev/null 2>&1 || { echo "FreeRADIUS container not found." >&2; exit 2; }

# Créer un utilisateur de test dans PostgreSQL
echo "Création d'un utilisateur de test..."
docker compose exec -T db psql -U phase4_admin -d access_control <<'SQL'
INSERT INTO users (matricule, password_hash, user_type, status, first_name, last_name)
VALUES ('TESTUSER', '$argon2id$v=19$m=65536,t=3,p=4$S2FsdmFkb2dlbmVyYXRpb24$X5Yz1Q2W3E4R5T6Y7U8I9O0P1Q2W3E4R5T6Y7U8I9O', 'student', 'active', 'Test', 'User')
ON CONFLICT (matricule) DO UPDATE SET password_hash = EXCLUDED.password_hash, status = 'active';
SQL

# Créer un groupe et un créneau horaire pour l'utilisateur
echo "Configuration du créneau horaire..."
docker compose exec -T db psql -U phase4_admin -d access_control <<'SQL'
INSERT INTO groups (name, access_policy) VALUES ('test-group', 'allow') ON CONFLICT DO NOTHING;
INSERT INTO programs (name, level_id) VALUES ('test-program', 1) ON CONFLICT DO NOTHING;
INSERT INTO courses (code, name, program_id) VALUES ('TEST101', 'Test Course', 1) ON CONFLICT DO NOTHING;
INSERT INTO groups_courses (group_id, course_id) SELECT 1, 1 ON CONFLICT DO NOTHING;
INSERT INTO users_groups (user_id, group_id) SELECT (SELECT id FROM users WHERE matricule = 'TESTUSER'), 1 ON CONFLICT DO NOTHING;
INSERT INTO timetable_entries (course_id, day_of_week, start_time, end_time) VALUES (1, 1, '08:00:00', '18:00:00') ON CONFLICT DO NOTHING;
SQL

# Test d'authentification avec radclient
echo "Test d'authentification RADIUS..."
sid="test-session-$(date -u +%Y%m%dT%H%M%SZ)-$$"
response="$(printf 'User-Name = "TESTUSER"\nUser-Password = "testpassword123"\nNAS-Identifier = "lab-nas"\nCalling-Station-Id = "AA:BB:CC:DD:EE:FF"\nCalled-Station-Id = "TEST-SSID"\nAcct-Session-Id = "%s"\n' "$sid" | docker exec -i "$CONTAINER" sh -c 's=$(cat /run/secrets/radius_shared_secret); exec radclient -r 1 -t 4 127.0.0.1:1812 auth "$s"' 2>&1)"
rc=$?

echo "Response: $response"
echo "Exit code: $rc"

if [[ $rc -eq 0 && "$response" == *"Access-Accept"* ]]; then
  echo "✓ Access-Accept reçu"
  exit 0
else
  echo "✗ Access-Accept non reçu"
  exit 1
fi
