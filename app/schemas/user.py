"""
Schémas pour les utilisateurs.
"""
from pydantic import BaseModel, Field
from app.schemas.base import ORMModel


class LoginInput(BaseModel):
    """Données de connexion (matricule + mot de passe)."""
    matricule: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=1, max_length=200)


class UserCreate(BaseModel):
    """Données pour créer un nouvel utilisateur."""
    matricule: str = Field(min_length=1, max_length=80)
    password: str = Field(min_length=12, max_length=200)  # Minimum 12 caractères
    first_name: str = Field(default="", max_length=100)
    last_name: str = Field(default="", max_length=100)
    user_type: str = "student"
    group_id: int | None = None
    role: str = "user"


class UserUpdate(BaseModel):
    """Données pour modifier un utilisateur (champs optionnels)."""
    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    user_type: str | None = None
    group_id: int | None = None
    status: str | None = None
    role: str | None = None


class UserView(ORMModel):
    """Vue publique d'un utilisateur (sans mot de passe)."""
    id: int
    matricule: str
    first_name: str
    last_name: str
    user_type: str
    status: str
    group_id: int | None
