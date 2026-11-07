"""
Couche cœur de l'application.

Contient la configuration, la connexion à la base de données
et les fonctions de sécurité.
"""
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine, get_db
from app.core.security import hash_password, verify_password, role_names, assign_role

__all__ = ["settings", "Base", "SessionLocal", "engine", "get_db", "hash_password", "verify_password", "role_names", "assign_role"]
