"""
Routeur pour le journal d'événements.
"""
import csv
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from io import StringIO
from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.models.access import AccessEvent
from app.schemas.event import EventView
from app.routers.common import current_user, admin_only
from app.core.config import settings

admin = APIRouter(prefix="/api/admin/events", tags=["events"])


def filtered_events(db: Session, q: str = "", event_type: str = "", result: str = "", user_id: int | None = None, date_from: date | None = None, date_to: date | None = None):
    query = db.query(AccessEvent)
    if q:
        pattern = f"%{q[:100]}%"
        query = query.filter(or_(AccessEvent.reason.ilike(pattern), AccessEvent.event_type.ilike(pattern), AccessEvent.correlation_id.ilike(pattern)))
    if event_type:
        query = query.filter(AccessEvent.event_type == event_type[:50])
    if result:
        query = query.filter(AccessEvent.result == result[:30])
    if user_id is not None:
        query = query.filter(AccessEvent.user_id == user_id)
    if date_from:
        local_zone = ZoneInfo(settings.app_timezone)
        query = query.filter(AccessEvent.created_at >= datetime.combine(date_from, time.min, tzinfo=local_zone).astimezone(timezone.utc))
    if date_to:
        local_zone = ZoneInfo(settings.app_timezone)
        query = query.filter(AccessEvent.created_at < datetime.combine(date_to + timedelta(days=1), time.min, tzinfo=local_zone).astimezone(timezone.utc))
    return query


@admin.get("")
def events(limit: int = 100, offset: int = 0, q: str = "", event_type: str = "", result: str = "", user_id: int | None = None, date_from: date | None = None, date_to: date | None = None, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Liste filtrable des événements d'audit."""
    query = filtered_events(db, q, event_type, result, user_id, date_from, date_to)
    return [EventView.model_validate(x) for x in query.order_by(AccessEvent.created_at.desc()).offset(max(offset, 0)).limit(min(max(limit, 1), 200)).all()]


@admin.get("/export.csv")
def export_events(q: str = "", event_type: str = "", result: str = "", user_id: int | None = None, date_from: date | None = None, date_to: date | None = None, _user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Export contrôlé des événements filtrés, limité aux 5 000 plus récents."""
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["id", "date_utc", "user_id", "actor_id", "session_id", "correlation_id", "type", "résultat", "motif"])
    for row in filtered_events(db, q, event_type, result, user_id, date_from, date_to).order_by(AccessEvent.created_at.desc()).limit(5000):
        safe_reason = row.reason or ""
        if safe_reason[:1] in {"=", "+", "-", "@", "\t", "\r"}:
            safe_reason = "'" + safe_reason
        writer.writerow([row.id, row.created_at.isoformat(), row.user_id, row.actor_id, row.session_id, row.correlation_id, row.event_type, row.result, safe_reason])
    return Response(output.getvalue(), media_type="text/csv; charset=utf-8", headers={"Content-Disposition": 'attachment; filename="journal-evenements.csv"', "Cache-Control": "no-store"})
