"""
Gestion du cycle de vie des sessions d'accès.

Ce module contient la logique d'expiration des sessions indépendamment du framework web.
Il est appelé périodiquement par le worker expire_access_sessions dans main.py.
"""
from datetime import datetime, timezone
from sqlalchemy import and_, or_
from sqlalchemy.orm import Session
from app.models import AccessEvent, AccessSession
from app.adapters.router_adapter import RouterAdapter
from app.adapters import safe_revoke


async def expire_due_sessions(db: Session, adapter: RouterAdapter, now: datetime | None = None) -> int:
    """
    Expire les sessions dont la date d'expiration est passée.
    
    Fonctionnement:
    1. Recherche les sessions expirées (expires_at <= now)
    2. Pour chaque session: tente la révocation sur le routeur si router_ref existe
    3. Met à jour le statut de la session selon le résultat de la révocation
    4. Enregistre un événement d'audit pour chaque session traitée
    
    Retourne le nombre de sessions traitées (max 100 par appel pour éviter la surcharge).
    """
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now doit contenir un fuseau horaire")
    due = db.query(AccessSession).filter(
        AccessSession.expires_at <= now,
        or_(
            AccessSession.status.in_(["active", "pending"]),
            and_(AccessSession.status == "revoke_pending", AccessSession.router_ref.is_not(None)),
        ),
    ).order_by(AccessSession.expires_at).limit(100).all()
    for session in due:
        if session.router_ref:
            # Session avec référence routeur: tente la révocation
            result = await safe_revoke(adapter, session.router_ref)
            if result.confirmed:
                session.status = "expired"
                session.network_result = "confirmed_closed"
                session.ended_at = now
                session.close_reason = "scheduled_expiry"
            else:
                session.status = "revoke_pending"
                session.network_result = "unconfirmed"
                session.close_reason = "scheduled_expiry_unconfirmed"
            reason = result.detail
        elif session.status in {"active", "revoke_pending"}:
            # Session active sans référence routeur: marque pour révocation
            session.status = "revoke_pending"
            session.network_result = "unconfirmed"
            session.close_reason = "missing_network_reference"
            reason = "session_missing_router_reference"
        else:
            # Session pending sans référence: expire simplement
            session.status = "expired"
            session.network_result = "not_confirmed_before_expiry"
            session.ended_at = now
            session.close_reason = "no_network_session_confirmed"
            reason = "no_confirmed_router_session"
        db.add(AccessEvent(user_id=session.user_id, session_id=session.id, event_type="session_expiry", result=session.status, reason=reason[:200]))
    db.commit()
    return len(due)
