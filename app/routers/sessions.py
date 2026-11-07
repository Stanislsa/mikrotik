"""
Routeur pour la gestion des sessions d'accès.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.models.access import AccessSession
from app.routers.common import current_user, admin_only

admin = APIRouter(prefix="/api/admin/sessions", tags=["sessions"])


@admin.get("")
def sessions(limit: int = 100, offset: int = 0, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Liste les sessions d'accès."""
    rows = db.query(AccessSession).order_by(AccessSession.started_at.desc()).offset(offset).limit(min(max(limit, 1), 200)).all()
    return [
        {
            "id": x.id,
            "user_id": x.user_id,
            "status": x.status,
            "started_at": x.started_at.isoformat(),
            "expires_at": x.expires_at.isoformat() if x.expires_at else None,
            "client_ip": x.client_ip,
            "mac_address": x.mac_address,
            "network_session_id": x.network_session_id,
            "nas_identifier": x.nas_identifier,
            "network_result": x.network_result,
            "close_reason": x.close_reason,
        }
        for x in rows
    ]
