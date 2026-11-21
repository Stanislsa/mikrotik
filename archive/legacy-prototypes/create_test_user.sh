#!/bin/bash
curl -X POST http://127.0.0.1:8000/api/users \
  -H 'Content-Type: application/json' \
  -d '{"matricule": "testuser", "password": "testpass"}'
