"""
Configuration de la connexion à la base de données avec SQLAlchemy.

Ce module initialise le moteur de base de données et fournit
une fabrique de sessions pour les requêtes.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from app.core.config import settings


class Base(DeclarativeBase):
    """
    Classe de base pour tous les modèles ORM.
    
    Les modèles dans models.py héritent de cette classe.
    """
    pass


# Arguments de connexion spécifiques à SQLite (check_same_thread=False)
# Pour PostgreSQL/MySQL, ces arguments ne sont pas utilisés
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}

# Configuration du pool de connexions
# Valeurs adaptées à un environnement de laboratoire
pool_size = 5
max_overflow = 10
pool_recycle = 3600  # Recycler les connexions après 1 heure (PostgreSQL timeout par défaut)
pool_timeout = 30

# Moteur de base de données avec pool configuré et pool_pre_ping pour vérifier la connexion
engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    pool_size=pool_size,
    max_overflow=max_overflow,
    pool_recycle=pool_recycle,
    pool_timeout=pool_timeout,
    connect_args=connect_args,
)

# Fabrique de sessions (autoflush=False pour contrôler quand flusher)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    """
    Dependency injection pour FastAPI.
    
    Fournit une session de base de données pour chaque requête
    et la ferme automatiquement après traitement.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
