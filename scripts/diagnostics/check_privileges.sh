#!/bin/bash
cd /home/adriano/projets/controle-acces-mikrotik

docker compose exec db psql -U phase4_admin -d access_control -c "SELECT grantee, privilege_type FROM information_schema.role_table_grants WHERE table_schema = 'public' AND grantee = 'phase4_app' LIMIT 20;"

docker compose exec db psql -U phase4_admin -d access_control -c "SELECT grantee, privilege_type FROM information_schema.role_sequence_grants WHERE sequence_schema = 'public' AND grantee = 'phase4_app' LIMIT 20;"
