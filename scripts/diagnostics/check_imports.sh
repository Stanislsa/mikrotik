#!/bin/bash
cd /home/adriano/projets/controle-acces-mikrotik
docker compose exec app python -c 'from app.routers.auth import api; print("Imports OK")'
