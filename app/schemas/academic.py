"""
Schémas pour les données académiques (programmes, niveaux, groupes).
"""
from pydantic import BaseModel, Field


class GroupCreate(BaseModel):
    """Données pour créer un groupe d'étudiants."""
    level_id: int
    name: str = Field(min_length=1, max_length=100)
    academic_year: str = Field(default="", max_length=20)


class GroupUpdate(BaseModel):
    """Données pour modifier un groupe."""
    name: str | None = Field(default=None, min_length=1, max_length=100)
    academic_year: str | None = Field(default=None, max_length=20)
    status: str | None = None


class ProgramUpdate(BaseModel):
    """Données pour modifier un programme."""
    name: str | None = Field(default=None, min_length=1, max_length=160)
    status: str | None = None


class LevelUpdate(BaseModel):
    """Données pour modifier un niveau."""
    name: str | None = Field(default=None, min_length=1, max_length=80)
    status: str | None = None
