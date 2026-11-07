"""
Fonctions communes utilisées par plusieurs routeurs.
"""
from datetime import datetime, timezone
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import role_names
from app.models.access import AccessEvent, AccessSession
from app.models.user import User
from app.adapters import safe_revoke
from app.adapters.router_adapter import router as network_router


def event(db: Session, event_type: str, result: str, reason: str = "", user_id: int | None = None, actor_id: int | None = None, session_id: int | None = None):
    """Enregistre un événement d'audit."""
    db.add(AccessEvent(user_id=user_id, actor_id=actor_id, session_id=session_id, event_type=event_type, result=result, reason=reason[:200]))


async def revoke_user_sessions(db: Session, user: User, actor_id: int | None, reason: str):
    """Révoque toutes les sessions actives d'un utilisateur."""
    rows = db.query(AccessSession).filter(AccessSession.user_id == user.id, AccessSession.status.in_(["active", "pending", "revoke_pending"])).all()
    for item in rows:
        if item.status == "pending" and not item.router_ref:
            item.status = "closed"
            item.network_result = "not_required"
            item.ended_at = datetime.now(timezone.utc)
            item.close_reason = reason
            result_name = "closed_no_confirmed_network_session"
        else:
            result = await safe_revoke(network_router, item.router_ref)
            if result.confirmed:
                item.status = "revoked"
                item.network_result = "confirmed_closed"
                item.ended_at = datetime.now(timezone.utc)
                item.close_reason = reason
                result_name = "confirmed"
            else:
                item.status = "revoke_pending"
                item.network_result = "unconfirmed"
                item.ended_at = None
                item.close_reason = reason + "_unconfirmed"
                result_name = "unconfirmed"
        event(db, "session_security_revocation", result_name, reason, user.id, actor_id, item.id)


async def revoke_ineligible_user_sessions(db: Session, user: User, actor_id: int | None, reason: str):
    """Révoque les sessions si l'utilisateur n'est plus éligible."""
    from app.services import evaluate_access
    decision = evaluate_access(db, user)
    if decision["allowed"]:
        expires_at = datetime.fromisoformat(decision["period_end"]).astimezone(timezone.utc) if decision.get("period_end") else None
        rows = db.query(AccessSession).filter(AccessSession.user_id == user.id, AccessSession.status.in_(["active", "pending"])).all()
        for item in rows:
            item.expires_at = expires_at
        return
    await revoke_user_sessions(db, user, actor_id, reason)


async def revoke_ineligible_group_sessions(db: Session, group_id: int, actor_id: int | None, reason: str):
    """Révoque les sessions de tous les utilisateurs d'un groupe si non éligibles."""
    user_ids = db.query(AccessSession.user_id).join(User, AccessSession.user_id == User.id).filter(
        User.group_id == group_id,
        AccessSession.status.in_(["active", "pending", "revoke_pending"]),
    ).distinct().all()
    for (user_id,) in user_ids:
        user = db.get(User, user_id)
        if user:
            await revoke_ineligible_user_sessions(db, user, actor_id, reason)


def current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Dependency pour obtenir l'utilisateur authentifié."""
    import hmac
    user_id = request.session.get("user_id")
    user = db.get(User, user_id) if user_id else None
    if not user or user.status != "active" or request.session.get("session_version") != user.session_version:
        request.session.clear()
        raise HTTPException(status_code=401, detail="Authentification requise")
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        supplied = request.headers.get("x-csrf-token", "")
        expected = request.session.get("csrf_token", "")
        if not supplied or not expected or not hmac.compare_digest(supplied, expected):
            raise HTTPException(status_code=403, detail="Jeton CSRF absent ou invalide")
    return user


def administrator(user: User = Depends(current_user)) -> User:
    """Dependency pour vérifier que l'utilisateur est administrateur."""
    if "admin" not in role_names(user):
        raise HTTPException(status_code=403, detail="Permission insuffisante")
    return user


def schedule_editor(user: User = Depends(current_user)) -> User:
    """Dependency pour vérifier que l'utilisateur peut éditer l'emploi du temps."""
    if not role_names(user).intersection({"admin", "schedule_manager"}):
        raise HTTPException(status_code=403, detail="Permission insuffisante")
    return user


def admin_only(user: User = Depends(current_user)) -> User:
    """Dependency pour vérifier que l'utilisateur est administrateur."""
    if "admin" not in role_names(user):
        raise HTTPException(status_code=403, detail="Permission insuffisante")
    return user
