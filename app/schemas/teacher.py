"""
Schémas pour les enseignants.
"""
from pydantic import BaseModel, EmailStr, Field
from app.schemas.base import ORMModel


class TeacherCreate(BaseModel):
    """Données pour créer un enseignant."""
    matricule: str = Field(min_length=1, max_length=80)
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    email: EmailStr


class TeacherUpdate(BaseModel):
    """Données pour modifier un enseignant (champs optionnels)."""
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    email: EmailStr | None = None
    status: str | None = None


class TeacherView(ORMModel):
    """Vue publique d'un enseignant."""
    id: int
    matricule: str
    first_name: str
    last_name: str
    email: str
    status: str
