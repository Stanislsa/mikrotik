# Imports pour le modèle enseignant
from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.user import now_utc


class Teacher(Base):
    """
    Modèle représentant un enseignant responsable d'un cours.
    
    Entité métier indépendante de User (compte applicatif).
    Un enseignant peut exister sans compte applicatif.
    
    Champs:
    - matricule: identifiant unique de l'enseignant
    - first_name: prénom
    - last_name: nom
    - email: adresse email unique
    - status: 'active' ou 'inactive'
    """
    __tablename__ = "teachers"
    id: Mapped[int] = mapped_column(primary_key=True)
    matricule: Mapped[str] = mapped_column(String(80), unique=True)
    first_name: Mapped[str] = mapped_column(String(100))
    last_name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(160), unique=True)
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
