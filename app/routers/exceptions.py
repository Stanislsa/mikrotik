"""
Routeur pour la gestion des exceptions d'accès.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.models.access import AccessException
from app.schemas.access import AccessExceptionCreate, AccessExceptionUpdate
from app.routers.common import event, current_user, admin_only

admin = APIRouter(prefix="/api/admin/exceptions", tags=["exceptions"])


@admin.get("")
def list_exceptions(_actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    rows = db.query(AccessException).order_by(AccessException.created_at.desc()).all()
    return [{"id": x.id, "user_id": x.user_id, "user_matricule": x.user.matricule if x.user else None, "group_id": x.group_id, "group_name": x.group.name if x.group else None, "action": x.action, "valid_from": x.valid_from.isoformat(), "valid_until": x.valid_until.isoformat(), "reason": x.reason, "status": x.status, "created_at": x.created_at.isoformat()} for x in rows]


@admin.post("", status_code=201)
def create_exception(data: AccessExceptionCreate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Crée une nouvelle exception d'accès."""
    if (data.user_id is None) == (data.group_id is None):
        raise HTTPException(422, "Spécifier soit user_id soit group_id, mais pas les deux")
    if data.action not in {"allow", "deny"}:
        raise HTTPException(422, "Action doit être 'allow' ou 'deny'")
    if data.valid_from >= data.valid_until:
        raise HTTPException(422, "valid_from doit être avant valid_until")
    item = AccessException(user_id=data.user_id, group_id=data.group_id, action=data.action, valid_from=data.valid_from, valid_until=data.valid_until, reason=data.reason[:200], created_by=actor.id)
    db.add(item); db.flush(); event(db, "exception_created", "success", f"{data.action}:{data.user_id or data.group_id}", actor_id=actor.id); db.commit()
    return {"id": item.id}


@admin.patch("/{exception_id}")
def update_exception(exception_id: int, data: AccessExceptionUpdate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Modifie les dates, la décision, le motif ou le statut d'une exception."""
    item = db.get(AccessException, exception_id)
    if not item:
        raise HTTPException(404, "Exception introuvable")
    values = data.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(422, "Aucune modification fournie")
    if values.get("status") not in (None, "active", "disabled"):
        raise HTTPException(422, "Statut invalide")
    if values.get("action") not in (None, "allow", "deny"):
        raise HTTPException(422, "Action invalide")
    start = values.get("valid_from", item.valid_from)
    end = values.get("valid_until", item.valid_until)
    if start >= end:
        raise HTTPException(422, "valid_from doit être avant valid_until")
    for key, value in values.items():
        setattr(item, key, value)
    event(db, "exception_updated", "success", ",".join(values), item.user_id, actor.id)
    db.commit()
    return {"id": item.id, "status": item.status}
