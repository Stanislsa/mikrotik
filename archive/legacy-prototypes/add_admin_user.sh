#!/bin/bash
# Add admin user to database via API
curl -X POST http://172.19.0.3:8000/api/auth/register \
  -H 'Content-Type: application/json' \
  -d @- <<EOF
{
  "matricule": "admin",
  "password": "admin"
}
EOF
