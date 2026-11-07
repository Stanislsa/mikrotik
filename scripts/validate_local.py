"""Check ORM schema creation and representative rules with existing dependencies only."""
from datetime import datetime, timedelta, timezone
import asyncio
import sys
from pathlib import Path
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import Session

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.database import Base
from app.decision import evaluate_access
from app.models import AccessEvent, AccessException, AccessSession, Course, Group, Level, Program, TimetableEntry, User
from app.router_adapter import MockRouterAdapter
from app.retention import purge_old_events
from app.session_lifecycle import expire_due_sessions


def main():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    tables = set(inspect(engine).get_table_names())
    required = {"users", "groups", "courses", "timetable_entries", "access_sessions", "access_events", "access_exceptions"}
    assert required.issubset(tables), f"Tables manquantes: {required - tables}"
    assert "expires_at" in {column["name"] for column in inspect(engine).get_columns("access_sessions")}
    assert {"network_session_id", "nas_identifier", "close_reason"}.issubset({column["name"] for column in inspect(engine).get_columns("access_sessions")})
    assert "session_version" in {column["name"] for column in inspect(engine).get_columns("users")}
    now = datetime(2026, 11, 1, 12, 0, tzinfo=timezone.utc)
    with Session(engine) as db:
        program = Program(code="CHECK", name="Contrôle")
        db.add(program); db.flush()
        level = Level(program_id=program.id, name="L1")
        db.add(level); db.flush()
        group = Group(level_id=level.id, name="A", academic_year="2026-2027")
        course = Course(code="CHECK101", name="Cours de contrôle")
        db.add_all([group, course]); db.flush()
        student = User(matricule="CHECK-001", password_hash="not-used", user_type="student", status="active", group_id=group.id)
        db.add(student); db.flush()
        db.add(TimetableEntry(group_id=group.id, course_id=course.id, weekday=now.weekday(), start_time="00:00", end_time="23:59", timezone_name="UTC", status="active"))
        db.flush()
        assert evaluate_access(db, student, now)["allowed"] is True
        db.add(AccessException(user_id=student.id, action="deny", valid_from=now-timedelta(minutes=5), valid_until=now+timedelta(minutes=10), reason="Contrôle du refus"))
        db.flush()
        assert evaluate_access(db, student, now)["reason"] == "temporary_exception_denied"
        exception = db.query(AccessException).filter_by(user_id=student.id).one()
        exception.status = "cancelled"
        program.status = "disabled"
        db.flush()
        assert evaluate_access(db, student, now)["reason"] == "outside_timetable"
        program.status = "active"
        level.status = "disabled"
        db.flush()
        assert evaluate_access(db, student, now)["reason"] == "outside_timetable"
        level.status = "active"
        other_group = Group(level_id=level.id, name="B", academic_year="2026-2027")
        db.add(other_group); db.flush()
        other_student = User(matricule="CHECK-002", password_hash="not-used", user_type="student", status="active", group_id=other_group.id)
        db.add(other_student); db.flush()
        assert evaluate_access(db, other_student, now)["reason"] == "outside_timetable"
        student.status = "disabled"
        db.flush()
        assert evaluate_access(db, student, now)["reason"] == "account_inactive"
        student.status = "active"
        active = AccessSession(user_id=student.id, status="active", router_ref="mock-expiry", decision="allow", network_result="confirmed", expires_at=now-timedelta(minutes=1))
        pending = AccessSession(user_id=student.id, status="pending", decision="allow", network_result="unconfirmed", expires_at=now-timedelta(minutes=1))
        db.add_all([active, pending]); db.flush()
        assert asyncio.run(expire_due_sessions(db, MockRouterAdapter("success"), now)) == 2
        assert active.status == "expired" and active.network_result == "confirmed_closed"
        assert active.close_reason == "scheduled_expiry"
        assert pending.status == "expired" and pending.network_result == "not_confirmed_before_expiry"
        assert pending.close_reason == "no_network_session_confirmed"
        failed = AccessSession(user_id=student.id, status="active", router_ref="mock-revoke-error", decision="allow", network_result="confirmed", expires_at=now-timedelta(minutes=1))
        db.add(failed); db.flush()
        asyncio.run(expire_due_sessions(db, MockRouterAdapter("revoke_error"), now))
        assert failed.status == "revoke_pending" and failed.ended_at is None
        assert failed.close_reason == "scheduled_expiry_unconfirmed"
        db.add_all([
            AccessEvent(event_type="demo", result="old", created_at=now-timedelta(days=31)),
            AccessEvent(event_type="demo", result="recent", created_at=now-timedelta(days=2)),
        ])
        db.flush()
        assert purge_old_events(db, 30, now) == 1
        assert purge_old_events(db, 0, now) == 0
    engine.dispose()
    success_adapter = MockRouterAdapter("success")
    authorized = asyncio.run(success_adapter.authorize("DEMO-001", "192.0.2.10"))
    assert authorized.confirmed and authorized.allowed is True and authorized.reference
    assert asyncio.run(success_adapter.revoke(authorized.reference)).confirmed
    rejected = asyncio.run(MockRouterAdapter("reject").authorize("DEMO-001"))
    assert rejected.confirmed and rejected.allowed is False
    offline_adapter = MockRouterAdapter("offline")
    offline = asyncio.run(offline_adapter.authorize("DEMO-001"))
    assert not offline.confirmed and offline.allowed is None
    assert asyncio.run(offline_adapter.health())["status"] == "unavailable"
    print("Schéma ORM, décision horaire et scénarios réseau simulés validés.")


if __name__ == "__main__":
    main()
