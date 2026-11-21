from app.services.decision_service import evaluate_access
from datetime import datetime, timedelta, timezone
from app.models import AccessException, Course, Group, Level, Program, TimetableEntry, User


def make_student(db, status="active"):
    program = Program(code="SCI", name="Sciences")
    db.add(program); db.flush()
    level = Level(program_id=program.id, name="L1")
    db.add(level); db.flush()
    group = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db.add(group); db.flush()
    student = User(matricule="ETU-001", password_hash="not-used", user_type="student", status=status, group_id=group.id)
    course = Course(code="INF101", name="Informatique")
    db.add_all([student, course]); db.flush()
    return student, group, course


def test_student_is_eligible_inside_active_recurrent_slot(db_session, utc_now):
    student, group, course = make_student(db_session)
    db_session.add(TimetableEntry(group_id=group.id, course_id=course.id, weekday=utc_now.weekday(), start_time="10:00", end_time="11:00", timezone_name="UTC", status="active"))
    db_session.flush()
    result = evaluate_access(db_session, student, utc_now)
    assert result["allowed"] is True
    assert result["reason"] == "valid_timetable_slot"


def test_student_is_denied_outside_slot(db_session, utc_now):
    student, _, _ = make_student(db_session)
    assert evaluate_access(db_session, student, utc_now)["reason"] == "outside_timetable"


def test_disabled_account_is_denied_even_during_slot(db_session, utc_now):
    student, group, course = make_student(db_session, "disabled")
    db_session.add(TimetableEntry(group_id=group.id, course_id=course.id, weekday=utc_now.weekday(), start_time="10:00", end_time="11:00", timezone_name="UTC", status="active"))
    db_session.flush()
    assert evaluate_access(db_session, student, utc_now)["reason"] == "account_inactive"


def test_cancelled_slot_does_not_grant_access(db_session, utc_now):
    student, group, course = make_student(db_session)
    db_session.add(TimetableEntry(group_id=group.id, course_id=course.id, weekday=utc_now.weekday(), start_time="10:00", end_time="11:00", timezone_name="UTC", status="cancelled"))
    db_session.flush()
    assert evaluate_access(db_session, student, utc_now)["reason"] == "outside_timetable"


def test_archived_course_does_not_grant_access(db_session, utc_now):
    student, group, course = make_student(db_session)
    course.status = "archived"
    db_session.add(TimetableEntry(group_id=group.id, course_id=course.id, weekday=utc_now.weekday(), start_time="10:00", end_time="11:00", timezone_name="UTC", status="active"))
    db_session.flush()
    assert evaluate_access(db_session, student, utc_now)["reason"] == "outside_timetable"


def test_staff_is_denied_until_policy_is_configured(db_session, utc_now):
    """RM-001: Le personnel est refusé par défaut tant que sa politique reste à valider."""
    staff = User(matricule="STAFF-1", password_hash="not-used", user_type="staff", status="active")
    db_session.add(staff); db_session.flush()
    result = evaluate_access(db_session, staff, utc_now)
    assert result["allowed"] is False
    assert result["reason"] == "staff_policy_not_configured"


def test_user_exception_can_temporarily_allow_staff(db_session, utc_now):
    staff = User(matricule="STAFF-2", password_hash="not-used", user_type="staff", status="active")
    db_session.add(staff); db_session.flush()
    db_session.add(AccessException(user_id=staff.id, action="allow", valid_from=utc_now-timedelta(minutes=5), valid_until=utc_now+timedelta(minutes=10), reason="Rattrapage planifié"))
    db_session.flush()
    result = evaluate_access(db_session, staff, utc_now)
    assert result["allowed"] is True
    assert result["reason"] == "temporary_exception_allowed"
    assert result["period_end"] == (utc_now+timedelta(minutes=10)).isoformat()


def test_deny_exception_overrides_group_allow(db_session, utc_now):
    student, group, _ = make_student(db_session)
    db_session.add_all([
        AccessException(group_id=group.id, action="allow", valid_from=utc_now-timedelta(minutes=5), valid_until=utc_now+timedelta(minutes=10), reason="TP de groupe"),
        AccessException(user_id=student.id, action="deny", valid_from=utc_now-timedelta(minutes=5), valid_until=utc_now+timedelta(minutes=10), reason="Compte suspendu temporairement"),
    ])
    db_session.flush()
    result = evaluate_access(db_session, student, utc_now)
    assert result["allowed"] is False
    assert result["reason"] == "temporary_exception_denied"


def test_exception_does_not_override_disabled_account(db_session, utc_now):
    student, _, _ = make_student(db_session, "disabled")
    db_session.add(AccessException(user_id=student.id, action="allow", valid_from=utc_now-timedelta(minutes=5), valid_until=utc_now+timedelta(minutes=10), reason="Essai"))
    db_session.flush()
    assert evaluate_access(db_session, student, utc_now)["reason"] == "account_inactive"


# RM-002: Tests des bornes strictes pour créneaux récurrents
def test_recurrent_slot_strict_boundaries(db_session):
    """Le début du créneau est inclus et sa fin est exclue, sans marge."""
    student, group, course = make_student(db_session)
    # Créneau récurrent le même jour que utc_now (2026-10-30 est un vendredi, weekday=4)
    db_session.add(TimetableEntry(group_id=group.id, course_id=course.id, weekday=4, start_time="10:00", end_time="11:00", timezone_name="UTC", status="active"))
    db_session.flush()

    # Le créneau 10:00-11:00 autorise 10:00, mais refuse 09:59 et 11:00.
    test_times = [
        (datetime(2026, 10, 30, 9, 59, tzinfo=timezone.utc), False),
        (datetime(2026, 10, 30, 10, 0, tzinfo=timezone.utc), True),
        (datetime(2026, 10, 30, 10, 59, tzinfo=timezone.utc), True),
        (datetime(2026, 10, 30, 11, 0, tzinfo=timezone.utc), False),
    ]
    for test_time, expected_allowed in test_times:
        result = evaluate_access(db_session, student, test_time)
        assert result["allowed"] == expected_allowed, f"Failed at {test_time}: expected {expected_allowed}, got {result['allowed']}"


# RM-002: Tests des bornes strictes pour créneaux ponctuels
def test_one_off_slot_strict_boundaries(db_session):
    """Le début du créneau ponctuel est inclus et sa fin est exclue."""
    student, group, course = make_student(db_session)
    # Créneau ponctuel le 2026-11-15 14:00-16:00 UTC
    db_session.add(TimetableEntry(group_id=group.id, course_id=course.id, specific_date=datetime(2026, 11, 15).date(), start_time="14:00", end_time="16:00", timezone_name="UTC", status="active"))
    db_session.flush()

    # Le créneau ponctuel 14:00-16:00 n'autorise aucun accès avant ou après.
    test_times = [
        (datetime(2026, 11, 15, 13, 59, tzinfo=timezone.utc), False),
        (datetime(2026, 11, 15, 14, 0, tzinfo=timezone.utc), True),
        (datetime(2026, 11, 15, 15, 59, tzinfo=timezone.utc), True),
        (datetime(2026, 11, 15, 16, 0, tzinfo=timezone.utc), False),
    ]
    for test_time, expected_allowed in test_times:
        result = evaluate_access(db_session, student, test_time)
        assert result["allowed"] == expected_allowed, f"Failed at {test_time}: expected {expected_allowed}, got {result['allowed']}"


