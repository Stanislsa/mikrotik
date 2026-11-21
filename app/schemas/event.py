"""
Schémas pour les événements d'audit.
"""
from datetime import datetime
from app.schemas.base import ORMModel


class EventView(ORMModel):
    """Vue d'un événement d'audit."""
    id: int
    user_id: int | None
    actor_id: int | None
    session_id: int | None
    correlation_id: str
    event_type: str
    result: str
    reason: str
    created_at: datetime
