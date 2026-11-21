"""
Test du flux complet d'un étudiant.

Ce test construit un scénario reproductible :
1. Créer un étudiant
2. Créer un programme
3. Créer un niveau
4. Créer un groupe
5. Affecter l'étudiant au groupe
6. Créer un cours
7. Ajouter un créneau horaire
8. Tester une demande d'accès pendant le créneau
9. Tester une demande en dehors du créneau
10. Vérifier les événements d'audit

Utilise des dates et heures déterministes.
"""
from datetime import datetime, timedelta, timezone

from app.core.security import hash_password
from app.models import AccessEvent, Course, Group, Level, Program, TimetableEntry, User
from app.services.decision_service import evaluate_access


def test_full_student_flow(db_session, utc_now):
    """Test du flux complet d'un étudiant."""
    
    # 1. Créer un programme
    program = Program(code="INF", name="Licence Informatique")
    db_session.add(program)
    db_session.flush()
    
    # 2. Créer un niveau
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    # 3. Créer un groupe
    group = Group(level_id=level.id, name="Groupe A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    # 4. Créer un étudiant
    student = User(
        matricule="ETU-2026-001",
        password_hash=hash_password("password12345678"),
        first_name="Jean",
        last_name="Dupont",
        user_type="student",
        status="active",
        group_id=group.id,
    )
    db_session.add(student)
    db_session.flush()
    
    # 5. Créer un cours
    course = Course(code="INF101", name="Introduction à l'informatique")
    db_session.add(course)
    db_session.flush()
    
    # 6. Ajouter un créneau horaire (lundi 10:00-11:00 UTC)
    # utc_now est lundi 2026-10-30 10:30 UTC
    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        weekday=utc_now.weekday(),  # Lundi = 0
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
        status="active",
        created_by=student.id,
    )
    db_session.add(entry)
    db_session.flush()
    
    # 7. Tester une demande d'accès pendant le créneau (10:30 UTC)
    result_during_slot = evaluate_access(db_session, student, utc_now)
    
    assert result_during_slot["allowed"] is True
    assert result_during_slot["reason"] == "valid_timetable_slot"
    assert result_during_slot["period_end"] is not None
    assert result_during_slot["course"] == "Introduction à l'informatique"
    
    # 8. Créer un événement d'audit pour l'accès autorisé
    event_during = AccessEvent(
        user_id=student.id,
        event_type="access_decision",
        result="allowed",
        reason=result_during_slot["reason"],
        details=f"course:{course.code}",
    )
    db_session.add(event_during)
    db_session.flush()
    
    # 9. Tester une demande en dehors du créneau (12:00 UTC)
    time_outside_slot = utc_now + timedelta(hours=1, minutes=30)
    result_outside_slot = evaluate_access(db_session, student, time_outside_slot)
    
    assert result_outside_slot["allowed"] is False
    assert result_outside_slot["reason"] == "outside_timetable"
    assert result_outside_slot["period_end"] is None
    
    # 10. Créer un événement d'audit pour l'accès refusé
    event_outside = AccessEvent(
        user_id=student.id,
        event_type="access_decision",
        result="denied",
        reason=result_outside_slot["reason"],
        details="outside_timetable_hours",
    )
    db_session.add(event_outside)
    db_session.flush()
    
    # 11. Vérifier les événements d'audit
    events = db_session.query(AccessEvent).filter_by(user_id=student.id).all()
    assert len(events) == 2
    assert events[0].result == "allowed"
    assert events[1].result == "denied"
    
    # 12. Vérifier la cohérence des données
    assert student.group_id == group.id
    assert group.level_id == level.id
    assert level.program_id == program.id
    assert entry.course_id == course.id
    assert entry.group_id == group.id


def test_student_flow_with_one_off_slot(db_session):
    """Test du flux avec un créneau ponctuel."""
    
    # Créer la structure
    program = Program(code="PHY", name="Licence Physique")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="M1")
    db_session.add(level)
    db_session.flush()
    
    group = Group(level_id=level.id, name="Groupe B", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    student = User(
        matricule="ETU-2026-002",
        password_hash=hash_password("password12345678"),
        user_type="student",
        status="active",
        group_id=group.id,
    )
    db_session.add(student)
    db_session.flush()
    
    course = Course(code="PHY301", name="Mécanique quantique")
    db_session.add(course)
    db_session.flush()
    
    # Créneau ponctuel le 15 novembre 2026 14:00-16:00 UTC
    specific_date = datetime(2026, 11, 15).date()
    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        weekday=None,
        specific_date=specific_date,
        start_time="14:00",
        end_time="16:00",
        timezone_name="UTC",
        status="active",
    )
    db_session.add(entry)
    db_session.flush()
    
    # Tester pendant le créneau (15 nov 2026 15:00 UTC)
    test_time_during = datetime(2026, 11, 15, 15, 0, tzinfo=timezone.utc)
    result_during = evaluate_access(db_session, student, test_time_during)
    
    assert result_during["allowed"] is True
    assert result_during["reason"] == "valid_timetable_slot"
    
    # Tester en dehors du créneau (même jour mais 13:00 UTC)
    test_time_before = datetime(2026, 11, 15, 13, 0, tzinfo=timezone.utc)
    result_before = evaluate_access(db_session, student, test_time_before)
    
    assert result_before["allowed"] is False
    assert result_before["reason"] == "outside_timetable"
    
    # Tester un autre jour (16 nov 2026 15:00 UTC)
    test_time_other_day = datetime(2026, 11, 16, 15, 0, tzinfo=timezone.utc)
    result_other_day = evaluate_access(db_session, student, test_time_other_day)
    
    assert result_other_day["allowed"] is False
    assert result_other_day["reason"] == "outside_timetable"


def test_student_flow_with_validity_period(db_session):
    """Test du flux avec une période de validité."""
    
    # Créer la structure
    program = Program(code="MAT", name="Licence Mathématiques")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L2")
    db_session.add(level)
    db_session.flush()
    
    group = Group(level_id=level.id, name="Groupe C", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    student = User(
        matricule="ETU-2026-003",
        password_hash=hash_password("password12345678"),
        user_type="student",
        status="active",
        group_id=group.id,
    )
    db_session.add(student)
    db_session.flush()
    
    course = Course(code="MAT201", name="Algèbre linéaire")
    db_session.add(course)
    db_session.flush()
    
    # Créneau récurrent avec période de validité (1er sept - 15 déc 2026)
    # Utiliser lundi (weekday=0) pour correspondre à utc_now fixture
    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        weekday=0,  # Lundi
        start_time="09:00",
        end_time="11:00",
        timezone_name="UTC",
        valid_from=datetime(2026, 9, 1).date(),
        valid_until=datetime(2026, 12, 15).date(),
        status="active",
    )
    db_session.add(entry)
    db_session.flush()
    
    # Utiliser un lundi (26 oct 2026 est un lundi)
    test_time_valid = datetime(2026, 10, 26, 10, 0, tzinfo=timezone.utc)  # Lundi
    result_valid = evaluate_access(db_session, student, test_time_valid)
    
    assert result_valid["allowed"] is True
    assert result_valid["reason"] == "valid_timetable_slot"
    
    # Tester avant la période de validité (lundi 3 août 2026 10:00 UTC)
    test_time_before = datetime(2026, 8, 3, 10, 0, tzinfo=timezone.utc)  # Lundi
    result_before = evaluate_access(db_session, student, test_time_before)
    
    assert result_before["allowed"] is False
    assert result_before["reason"] == "outside_timetable"
    
    # Tester après la période de validité (lundi 21 déc 2026 10:00 UTC)
    test_time_after = datetime(2026, 12, 21, 10, 0, tzinfo=timezone.utc)  # Lundi
    result_after = evaluate_access(db_session, student, test_time_after)
    
    assert result_after["allowed"] is False
    assert result_after["reason"] == "outside_timetable"
