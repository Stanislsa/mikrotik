#!/bin/bash
cd /home/adriano/projets/controle-acces-mikrotik

docker compose ps

docker compose logs --tail=100 app

docker compose exec app python -c 'from app.main import app; print("FastAPI OK")'

docker compose exec app alembic current
