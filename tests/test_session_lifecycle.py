import asyncio
from datetime import datetime, timedelta, timezone

from app.adapters.router_adapter import MockRouterAdapter
from app.models import AccessEvent, AccessSession, User
from app.services.session_service import expire_due_sessions


def _add_expired_session(db_session, now, router_ref):
    user = User(matricule="EXPIRY-TEST", password_hash="unused", user_type="student", status="active")
    db_session.add(user)
    db_session.flush()
    session = AccessSession(
        user_id=user.id,
        status="active",
        router_ref=router_ref,
        expires_at=now - timedelta(minutes=1),
    )
    db_session.add(session)
    db_session.flush()
    return session


def test_expiry_records_confirmed_closure(db_session):
    now = datetime(2026, 11, 7, 12, 0, tzinfo=timezone.utc)
    session = _add_expired_session(db_session, now, "mock-active")

    processed = asyncio.run(expire_due_sessions(db_session, MockRouterAdapter("success"), now))

    assert processed == 1
    assert session.status == "expired"
    assert session.network_result == "confirmed_closed"
    assert session.close_reason == "scheduled_expiry"
    assert session.ended_at == now
    assert db_session.query(AccessEvent).filter_by(session_id=session.id, event_type="session_expiry").count() == 1


def test_expiry_preserves_unconfirmed_revoke_state(db_session):
    now = datetime(2026, 11, 7, 12, 0, tzinfo=timezone.utc)
    session = _add_expired_session(db_session, now, "mock-active")

    processed = asyncio.run(expire_due_sessions(db_session, MockRouterAdapter("revoke_error"), now))

    assert processed == 1
    assert session.status == "revoke_pending"
    assert session.network_result == "unconfirmed"
    assert session.close_reason == "scheduled_expiry_unconfirmed"
    assert session.ended_at is None
