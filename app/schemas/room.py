"""
Schémas pour les salles.
"""
from pydantic import BaseModel, Field
from app.schemas.base import ORMModel


class RoomCreate(BaseModel):
    """Données pour créer une salle."""
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=160)
    capacity: int | None = Field(default=None, ge=1)


class RoomUpdate(BaseModel):
    """Données pour modifier une salle (champs optionnels)."""
    name: str | None = Field(default=None, min_length=1, max_length=160)
    capacity: int | None = Field(default=None, ge=1)
    status: str | None = None


class RoomView(ORMModel):
    """Vue publique d'une salle."""
    id: int
    code: str
    name: str
    capacity: int | None
    status: str
