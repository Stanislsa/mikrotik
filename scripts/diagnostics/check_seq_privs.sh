#!/bin/bash
cd /home/adriano/projets/controle-acces-mikrotik
docker compose exec db psql -U phase4_admin -d access_control -c "SELECT grantee, privilege_type FROM information_schema.role_usage_grants WHERE object_schema = 'public' AND grantee = 'phase4_app';"
