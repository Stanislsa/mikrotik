#!/bin/bash
cd /home/adriano/projets/controle-acces-mikrotik

docker compose exec db psql -U phase4_admin -d access_control -c "SELECT rolname, rolsuper, rolcanlogin FROM pg_roles WHERE rolname IN ('phase4_admin', 'phase4_app', 'phase4_migrator', 'access_app', 'access_migrator') ORDER BY rolname;"

docker compose exec db psql -U phase4_admin -d access_control -c "SELECT tablename, tableowner FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;"
