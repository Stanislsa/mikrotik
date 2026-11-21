"""
Routeur pour la gestion des utilisateurs.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import hash_password, assign_role, role_names
from app.models.academic import Group
from app.models.user import User, UserRole
from app.schemas.user import UserCreate, UserUpdate
from app.routers.common import event, current_user, admin_only, revoke_user_sessions

admin = APIRouter(prefix="/api/admin/users", tags=["users"])


@admin.get("")
def users(q: str = "", limit: int = 100, offset: int = 0, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Liste les utilisateurs avec recherche et pagination."""
    query = db.query(User)
    if q:
        query = query.filter(User.matricule.ilike(f"%{q[:80]}%"))
    return [{"id": x.id, "matricule": x.matricule, "first_name": x.first_name, "last_name": x.last_name, "user_type": x.user_type, "status": x.status, "group_id": x.group_id, "roles": sorted(role_names(x))} for x in query.order_by(User.matricule).offset(offset).limit(min(limit, 200)).all()]


@admin.post("", status_code=201)
def create_user(data: UserCreate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Crée un nouvel utilisateur."""
    if data.user_type not in {"student", "staff"} or data.role not in {"user", "admin", "schedule_manager"}:
        raise HTTPException(422, "Type ou rôle invalide")
    if db.query(User).filter(func.lower(User.matricule) == data.matricule.strip().lower()).first():
        raise HTTPException(409, "Matricule déjà utilisé")
    if data.group_id and not db.get(Group, data.group_id):
        raise HTTPException(422, "Groupe introuvable")
    record = User(matricule=data.matricule.strip(), password_hash=hash_password(data.password), first_name=data.first_name, last_name=data.last_name, user_type=data.user_type, group_id=data.group_id)
    db.add(record)
    db.flush()
    assign_role(db, record, data.role)
    event(db, "user_created", "success", data.role, record.id, actor.id)
    db.commit()
    return {"id": record.id, "matricule": record.matricule}


@admin.patch("/{user_id}")
async def update_user(user_id: int, data: UserUpdate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Modifie un utilisateur."""
    record = db.get(User, user_id)
    if not record:
        raise HTTPException(404, "Compte introuvable")
    values = data.model_dump(exclude_unset=True)
    if values.get("user_type") not in (None, "student", "staff") or values.get("status") not in (None, "active", "disabled"):
        raise HTTPException(422, "Valeur invalide")
    if values.get("role") not in (None, "user", "admin", "schedule_manager"):
        raise HTTPException(422, "Rôle invalide")
    if values.get("group_id") and not db.get(Group, values["group_id"]):
        raise HTTPException(422, "Groupe introuvable")
    requested_role = values.pop("role", None)
    current_roles = role_names(record)
    role_changed = requested_role is not None and current_roles != {requested_role}
    revoke_sessions = role_changed or any(values.get(key, getattr(record, key)) != getattr(record, key) for key in ("status", "group_id", "user_type"))
    for key, value in values.items():
        setattr(record, key, value)
    if role_changed:
        record.roles.clear()
        db.flush()
        assign_role(db, record, requested_role)
        values["role"] = requested_role
    if revoke_sessions:
        record.session_version += 1
        await revoke_user_sessions(db, record, actor.id, "account_policy_changed")
    event(db, "user_updated", "success", ",".join(values), record.id, actor.id)
    db.commit()
    return {"id": record.id, "status": record.status}


@admin.post("/{user_id}/reset-password")
async def reset_password(user_id: int, data: dict, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Réinitialise le mot de passe d'un utilisateur."""
    password = data.get("password", "")
    if not isinstance(password, str) or len(password) < 12:
        raise HTTPException(422, "Le nouveau mot de passe doit contenir au moins 12 caractères")
    record = db.get(User, user_id)
    if not record:
        raise HTTPException(404, "Compte introuvable")
    record.password_hash = hash_password(password)
    record.session_version += 1
    await revoke_user_sessions(db, record, actor.id, "password_reset")
    event(db, "password_reset", "success", "admin_reset", record.id, actor.id)
    db.commit()
    return {"id": record.id, "updated": True}
