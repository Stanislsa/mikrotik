"""
Routeur pour la gestion des sessions d'accès.
"""
from datetime import date, datetime, time, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import or_, cast, String
from zoneinfo import ZoneInfo
from app.core.database import get_db
from app.models.user import User
from app.models.access import AccessSession
from app.routers.common import current_user, admin_only, event
from app.adapters import safe_revoke
from app.adapters.router_adapter import router as network_router
from app.core.config import settings

admin = APIRouter(prefix="/api/admin/sessions", tags=["sessions"])


@admin.get("")
def sessions(limit: int = 100, offset: int = 0, q: str = "", status: str = "", date_from: date | None = None, date_to: date | None = None, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Liste les sessions d'accès."""
    query = db.query(AccessSession)
    if q:
        pattern = f"%{q[:80]}%"
        query = query.filter(or_(cast(AccessSession.user_id, String).ilike(pattern), AccessSession.client_ip.ilike(pattern), AccessSession.mac_address.ilike(pattern)))
    if status:
        query = query.filter(AccessSession.status == status[:20])
    if date_from:
        local_zone = ZoneInfo(settings.app_timezone)
        query = query.filter(AccessSession.started_at >= datetime.combine(date_from, time.min, tzinfo=local_zone).astimezone(timezone.utc))
    if date_to:
        local_zone = ZoneInfo(settings.app_timezone)
        query = query.filter(AccessSession.started_at < datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=local_zone).astimezone(timezone.utc))
    rows = query.order_by(AccessSession.started_at.desc()).offset(max(offset, 0)).limit(min(max(limit, 1), 200)).all()
    return [
        {
            "id": x.id,
            "user_id": x.user_id,
            "status": x.status,
            "decision": x.decision,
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


@admin.post("/{session_id}/revoke")
async def revoke_session(session_id: int, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    item = db.get(AccessSession, session_id)
    if not item:
        raise HTTPException(404, "Session introuvable")
    if item.status not in {"active", "pending", "revoke_pending"}:
        raise HTTPException(409, "Cette session n’est plus révocable")
    if item.status == "pending" and not item.router_ref:
        item.status = "closed"
        item.network_result = "not_required"
        item.ended_at = datetime.now(timezone.utc)
        item.close_reason = "admin_revocation_no_confirmed_network_session"
        result = "closed_no_network_session"
    else:
        response = await safe_revoke(network_router, item.router_ref)
        if response.confirmed:
            item.status = "revoked"
            item.network_result = "confirmed_closed"
            item.ended_at = datetime.now(timezone.utc)
            item.close_reason = "admin_revocation"
            result = "confirmed"
        else:
            item.status = "revoke_pending"
            item.network_result = "unconfirmed"
            item.close_reason = "admin_revocation_unconfirmed"
            result = "unconfirmed"
    event(db, "admin_session_revocation", result, item.close_reason, item.user_id, actor.id, item.id)
    db.commit()
    return {"id": item.id, "status": item.status, "network_result": item.network_result}
