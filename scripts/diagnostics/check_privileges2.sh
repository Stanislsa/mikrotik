#!/bin/bash
cd /home/adriano/projets/controle-acces-mikrotik

docker compose exec db psql -U phase4_admin -d access_control -c "SELECT nsp.nspname as schema, c.relname as sequence, array_to_string(array_agg(a.grantee::text), ', ') as grants FROM pg_class c JOIN pg_namespace nsp ON c.relnamespace = nsp.oid JOIN pg_depend d ON d.objid = c.oid AND d.deptype = 'a' LEFT JOIN (SELECT grantee, objid, privilege_type FROM information_schema.role_table_grants WHERE table_schema = 'public') a ON a.objid = c.oid WHERE c.relkind = 'S' AND nsp.nspname = 'public' GROUP BY nsp.nspname, c.relname ORDER BY c.relname LIMIT 10;"
