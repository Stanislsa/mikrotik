"""
Routeur pour le journal d'événements.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.models.access import AccessEvent
from app.schemas.event import EventView
from app.routers.common import current_user, admin_only

admin = APIRouter(prefix="/api/admin/events", tags=["events"])


@admin.get("")
def events(limit: int = 100, offset: int = 0, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Liste les événements d'audit."""
    return [EventView.model_validate(x) for x in db.query(AccessEvent).order_by(AccessEvent.created_at.desc()).offset(offset).limit(min(limit, 200)).all()]
