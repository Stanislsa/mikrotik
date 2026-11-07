"""
Schémas pour les exceptions d'accès.
"""
from datetime import datetime
from pydantic import BaseModel, Field


class AccessExceptionCreate(BaseModel):
    """
    Données pour créer une exception d'accès.
    
    Soit user_id, soit group_id, mais pas les deux (XOR).
    action: 'allow' ou 'deny'.
    """
    user_id: int | None = None
    group_id: int | None = None
    action: str
    valid_from: datetime
    valid_until: datetime
    reason: str = Field(min_length=3, max_length=200)


class AccessExceptionUpdate(BaseModel):
    """Données pour modifier une exception (statut uniquement)."""
    status: str
