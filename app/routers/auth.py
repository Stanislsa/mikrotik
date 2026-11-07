"""
Routeur pour l'authentification.
"""
from datetime import datetime, timezone
import secrets
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import hash_password, verify_password
from app.models import AccessEvent, AccessSession, User
from app.schemas.user import LoginInput
from app.services import evaluate_access
from app.adapters import safe_authorize
from app.adapters.router_adapter import router as network_router
from app.routers.common import event, current_user

api = APIRouter(prefix="/api/auth")
attempts: dict[str, list[float]] = {}
DUMMY_PASSWORD_HASH = hash_password("timing-equalization-value-not-a-real-account")


@api.post("/login")
async def login(data: LoginInput, request: Request, db: Session = Depends(get_db)):
    """Connexion d'un utilisateur."""
    now = datetime.now(timezone.utc).timestamp()
    key = (request.client.host if request.client else "unknown")[:80]
    for stale_key in [attempt_key for attempt_key, stamps in attempts.items() if not any(now - stamp < 300 for stamp in stamps)]:
        attempts.pop(stale_key, None)
    recent_attempts = [stamp for stamp in attempts.get(key, []) if now - stamp < 300]
    if len(recent_attempts) >= 10:
        raise HTTPException(status_code=429, detail="Trop de tentatives. Réessayez dans quelques minutes.")
    user = db.query(User).filter(func.lower(User.matricule) == data.matricule.lower()).first()
    password_hash = user.password_hash if user else DUMMY_PASSWORD_HASH
    password_valid = verify_password(data.password, password_hash)
    if not user or user.status != "active" or not password_valid:
        if len(attempts) >= 10000 and key not in attempts:
            attempts.pop(next(iter(attempts)))
        attempts[key] = recent_attempts + [now]
        event(db, "authentication", "denied", "invalid_credentials", user.id if user else None)
        db.commit()
        raise HTTPException(status_code=401, detail="Identifiants invalides")
    decision = evaluate_access(db, user)
    expires_at = datetime.fromisoformat(decision["period_end"]).astimezone(timezone.utc) if decision.get("period_end") else None
    session = AccessSession(user_id=user.id, status="pending" if decision["allowed"] else "denied", decision="allow" if decision["allowed"] else "deny", network_result="unconfirmed" if decision["allowed"] else "not_requested", expires_at=expires_at, client_ip=key if key != "unknown" else None)
    db.add(session)
    db.flush()
    event(db, "access_decision", "eligible" if decision["allowed"] else "denied", decision["reason"], user.id, session_id=session.id)
    network = {"status": "not_requested", "attempted": False, "confirmed": False, "message": "La décision métier a refusé l'accès."}
    if decision["allowed"]:
        result = await safe_authorize(network_router, user.matricule, session.client_ip)
        session.router_ref = result.reference
        if result.confirmed and result.allowed is True:
            session.status = "active"
            session.network_result = "confirmed"
            network = {"status": "active", "attempted": result.attempted, "confirmed": True, "message": "Le réseau simulé confirme l'autorisation."}
            event(db, "router_authorization", "confirmed", result.detail, user.id, session_id=session.id)
        elif result.confirmed and result.allowed is False:
            session.status = "denied"
            session.network_result = "rejected"
            network = {"status": "rejected", "attempted": result.attempted, "confirmed": True, "message": "Le réseau a refusé l'autorisation."}
            event(db, "router_authorization", "rejected", result.detail, user.id, session_id=session.id)
        else:
            session.status = "pending"
            session.network_result = "unconfirmed"
            network = {"status": "unconfirmed", "attempted": result.attempted, "confirmed": False, "message": "L'éligibilité est calculée, mais le réseau n'a pas confirmé l'accès."}
            event(db, "router_authorization", "unconfirmed", result.detail, user.id, session_id=session.id)
    db.commit()
    request.session.clear()
    request.session["user_id"] = user.id
    request.session["session_version"] = user.session_version
    request.session["access_session_id"] = session.id
    request.session["csrf_token"] = secrets.token_urlsafe(32)
    return {"user": {"id": user.id, "matricule": user.matricule, "name": f"{user.first_name} {user.last_name}".strip()}, "decision": decision, "network": network}


@api.post("/logout")
async def logout(request: Request, user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Déconnexion d'un utilisateur."""
    from app.routers.common import current_user, revoke_user_sessions, safe_revoke
    session_id = request.session.get("access_session_id")
    session = db.query(AccessSession).filter(AccessSession.id == session_id, AccessSession.user_id == user.id, AccessSession.status.in_(["active", "pending", "revoke_pending"])).first() if session_id else None
    if session:
        if session.status == "pending" and not session.router_ref:
            session.status = "closed"
            session.ended_at = datetime.now(timezone.utc)
            session.close_reason = "user_logout_without_network_session"
            event(db, "session_logout", "closed", "no_router_session_confirmed", user.id, session_id=session.id)
        else:
            result = await safe_revoke(network_router, session.router_ref)
            if result.confirmed:
                session.status = "closed"
                session.network_result = "closed"
                session.ended_at = datetime.now(timezone.utc)
                session.close_reason = "user_logout"
                event(db, "session_logout", "closed", result.detail, user.id, session_id=session.id)
            else:
                session.status = "revoke_pending"
                session.close_reason = "user_logout_unconfirmed"
                event(db, "session_logout", "revoke_pending", result.detail, user.id, session_id=session.id)
        db.commit()
    request.session.clear()
    return {"ok": True}


@api.get("/csrf")
def csrf_token(request: Request, user: User = Depends(current_user)):
    """Obtient le jeton CSRF."""
    from app.routers.common import current_user
    token = request.session.get("csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf_token"] = token
    return {"csrf_token": token}


@api.get("/me")
def me(user: User = Depends(current_user)):
    """Informations sur l'utilisateur courant."""
    from app.core.security import role_names
    return {"id": user.id, "matricule": user.matricule, "first_name": user.first_name, "last_name": user.last_name, "user_type": user.user_type, "roles": sorted(role_names(user))}
