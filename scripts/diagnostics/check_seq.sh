#!/bin/bash
cd /home/adriano/projets/controle-acces-mikrotik
docker compose exec db psql -U phase4_admin -d access_control -c "SELECT c.relname as sequence FROM pg_class c JOIN pg_namespace nsp ON c.relnamespace = nsp.oid WHERE c.relkind = 'S' AND nsp.nspname = 'public' ORDER BY c.relname;"
