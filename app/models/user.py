# Imports pour les modèles utilisateur
from datetime import datetime, timezone
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base


def now_utc():
    """Retourne l'heure actuelle en UTC pour les timestamps par défaut."""
    return datetime.now(timezone.utc)


class User(Base):
    """
    Modèle représentant un utilisateur du système (étudiant ou personnel).
    
    Champs:
    - matricule: identifiant unique (case-insensitive via index)
    - password_hash: haché Argon2 du mot de passe (jamais stocké en clair)
    - user_type: 'student' ou 'staff'
    - status: 'active' ou 'inactive'
    - session_version: incrémenté pour invalider toutes les sessions d'un utilisateur
    - group_id: lien vers le groupe académique (SET NULL si groupe supprimé)
    """
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    matricule: Mapped[str] = mapped_column(String(80), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    first_name: Mapped[str] = mapped_column(String(100), default="")
    last_name: Mapped[str] = mapped_column(String(100), default="")
    user_type: Mapped[str] = mapped_column(String(20), default="student", index=True)
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)
    session_version: Mapped[int] = mapped_column(Integer, default=0, server_default="0")
    group_id: Mapped[int | None] = mapped_column(ForeignKey("groups.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    group: Mapped["Group | None"] = relationship(back_populates="users")
    roles: Mapped[list["UserRole"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    __table_args__ = (
        Index("ix_users_matricule", "matricule"),
        Index("uq_users_matricule_lower", func.lower(matricule), unique=True),
    )


class Role(Base):
    """
    Rôles pour le contrôle d'accès (RBAC).
    
    Exemples: 'admin', 'timetable_manager'
    """
    __tablename__ = "roles"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(40), unique=True)
    description: Mapped[str] = mapped_column(String(200), default="")


class UserRole(Base):
    """
    Table d'association many-to-many entre users et roles.
    CASCADE delete: suppression automatique si utilisateur ou rôle supprimé.
    """
    __tablename__ = "user_roles"
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True)
    user: Mapped[User] = relationship(back_populates="roles")
    role: Mapped[Role] = relationship()
