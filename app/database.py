"""Compatibilité d'import vers l'infrastructure de données modulaire."""
from app.core.database import Base, engine, SessionLocal, get_db

__all__ = ["Base", "engine", "SessionLocal", "get_db"]