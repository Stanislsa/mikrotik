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
    """Modifie une exception (statut uniquement)."""
    item = db.get(AccessException, exception_id)
    if not item:
        raise HTTPException(404, "Exception introuvable")
    if data.status not in {"active", "disabled"}:
        raise HTTPException(422, "Statut invalide")
    item.status = data.status
    event(db, "exception_updated", "success", data.status, actor_id=actor.id)
    db.commit()
    return {"id": item.id, "status": item.status}
