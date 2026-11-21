"""
Tests d'intégration PostgreSQL pour la gestion académique.

Ces tests utilisent PostgreSQL réel (via TEST_DATABASE_URL) et vérifient
les contraintes, relations et transactions.
"""
import os
from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.models import (
    AccessException,
    AccessEvent,
    AccessSession,
    Course,
    Group,
    Level,
    Program,
    Teacher,
    TimetableEntry,
    User,
)
from app.services.decision_service import evaluate_access

pytestmark = pytest.mark.skipif(
    not os.environ.get("TEST_DATABASE_URL", "").startswith("postgresql"),
    reason="Requires an isolated PostgreSQL test database",
)


def test_create_user(db_session):
    """Test de création d'un utilisateur."""
    user = User(
        matricule="TEST-001",
        password_hash=hash_password("testpassword123"),
        first_name="Test",
        last_name="User",
        user_type="student",
        status="active",
    )
    db_session.add(user)
    db_session.flush()
    
    retrieved = db_session.get(User, user.id)
    assert retrieved.matricule == "TEST-001"
    assert retrieved.first_name == "Test"
    assert retrieved.user_type == "student"
    assert retrieved.status == "active"


def test_create_program(db_session):
    """Test de création d'un programme."""
    program = Program(code="TEST-PROG", name="Test Program")
    db_session.add(program)
    db_session.flush()
    
    retrieved = db_session.get(Program, program.id)
    assert retrieved.code == "TEST-PROG"
    assert retrieved.name == "Test Program"
    assert retrieved.status == "active"


def test_create_level(db_session):
    """Test de création d'un niveau."""
    program = Program(code="TEST-PROG", name="Test Program")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    retrieved = db_session.get(Level, level.id)
    assert retrieved.program_id == program.id
    assert retrieved.name == "L1"
    assert retrieved.status == "active"


def test_create_group(db_session):
    """Test de création d'un groupe."""
    program = Program(code="TEST-PROG", name="Test Program")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    group = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    retrieved = db_session.get(Group, group.id)
    assert retrieved.level_id == level.id
    assert retrieved.name == "A"
    assert retrieved.academic_year == "2026-2027"
    assert retrieved.status == "active"


def test_assign_student_to_group(db_session):
    """Test d'affectation d'un étudiant à un groupe."""
    # Créer la structure académique
    program = Program(code="TEST-PROG", name="Test Program")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    group = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    # Créer l'étudiant
    student = User(
        matricule="STU-001",
        password_hash=hash_password("testpassword123"),
        first_name="Student",
        last_name="Test",
        user_type="student",
        status="active",
        group_id=group.id,
    )
    db_session.add(student)
    db_session.flush()
    
    # Vérifier l'affectation
    retrieved = db_session.get(User, student.id)
    assert retrieved.group_id == group.id
    
    # Vérifier la relation
    retrieved_group = db_session.get(Group, group.id)
    assert len(retrieved_group.users) == 1
    assert retrieved_group.users[0].id == student.id


def test_create_course(db_session):
    """Test de création d'un cours."""
    course = Course(code="TEST101", name="Test Course", session_type="course")
    db_session.add(course)
    db_session.flush()
    
    retrieved = db_session.get(Course, course.id)
    assert retrieved.code == "TEST101"
    assert retrieved.name == "Test Course"
    assert retrieved.session_type == "course"
    assert retrieved.status == "active"


def test_create_timetable_entry_recurrent(db_session):
    """Test de création d'un créneau horaire récurrent."""
    # Créer la structure
    program = Program(code="TEST-PROG", name="Test Program")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    group = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    course = Course(code="TEST101", name="Test Course")
    db_session.add(course)
    db_session.flush()
    
    # Créer un créneau récurrent (lundi 10:00-11:00)
    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        weekday=0,  # Lundi
        specific_date=None,
        start_time="10:00",
        end_time="11:00",
        timezone_name="Africa/Abidjan",
        status="active",
    )
    db_session.add(entry)
    db_session.flush()
    
    retrieved = db_session.get(TimetableEntry, entry.id)
    assert retrieved.weekday == 0
    assert retrieved.specific_date is None
    assert retrieved.start_time == "10:00"
    assert retrieved.end_time == "11:00"


def test_create_timetable_entry_one_off(db_session):
    """Test de création d'un créneau horaire ponctuel."""
    # Créer la structure
    program = Program(code="TEST-PROG", name="Test Program")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    group = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    course = Course(code="TEST101", name="Test Course")
    db_session.add(course)
    db_session.flush()
    
    # Créer un créneau ponctuel
    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        weekday=None,
        specific_date=datetime(2026, 11, 15).date(),
        start_time="14:00",
        end_time="16:00",
        timezone_name="Africa/Abidjan",
        status="active",
    )
    db_session.add(entry)
    db_session.flush()
    
    retrieved = db_session.get(TimetableEntry, entry.id)
    assert retrieved.weekday is None
    assert retrieved.specific_date == datetime(2026, 11, 15).date()
    assert retrieved.start_time == "14:00"
    assert retrieved.end_time == "16:00"


def test_decision_engine_during_slot(db_session):
    """Test du moteur de décision pendant un créneau."""
    # Créer la structure complète
    program = Program(code="TEST-PROG", name="Test Program")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    group = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    student = User(
        matricule="STU-001",
        password_hash=hash_password("testpassword123"),
        user_type="student",
        status="active",
        group_id=group.id,
    )
    db_session.add(student)
    db_session.flush()
    
    course = Course(code="TEST101", name="Test Course")
    db_session.add(course)
    db_session.flush()
    
    # Créneau lundi 10:00-11:00 UTC
    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        weekday=0,  # Lundi
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
        status="active",
    )
    db_session.add(entry)
    db_session.flush()
    
    # Tester pendant le créneau (lundi 10: UTC)
    test_time = datetime(2026, 11, 10, 10, 30, tzinfo=timezone.utc)  # Lundi
    result = evaluate_access(db_session, student, test_time)
    
    assert result["allowed"] is True
    assert result["reason"] == "valid_timetable_slot"
    assert result["period_end"] is not None


def test_decision_engine_outside_slot(db_session):
    """Test du moteur de décision en dehors d'un créneau."""
    # Créer la structure complète
    program = Program(code="TEST-PROG", name="Test Program")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    group = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    student = User(
        matricule="STU-001",
        password_hash=hash_password("testpassword123"),
        user_type="student",
        status="active",
        group_id=group.id,
    )
    db_session.add(student)
    db_session.flush()
    
    course = Course(code="TEST101", name="Test Course")
    db_session.add(course)
    db_session.flush()
    
    # Créneau lundi 10:00-11:00 UTC
    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        weekday=0,  # Lundi
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
        status="active",
    )
    db_session.add(entry)
    db_session.flush()
    
    # Tester en dehors du créneau (lundi 12:00 UTC)
    test_time = datetime(2026, 11, 10, 12, 0, tzinfo=timezone.utc)  # Lundi
    result = evaluate_access(db_session, student, test_time)
    
    assert result["allowed"] is False
    assert result["reason"] == "outside_timetable"


def test_exception_allow(db_session):
    """Test d'une exception ALLOW."""
    # Créer un étudiant sans groupe
    student = User(
        matricule="STU-001",
        password_hash=hash_password("testpassword123"),
        user_type="student",
        status="active",
    )
    db_session.add(student)
    db_session.flush()
    
    # Créer une exception allow
    now = datetime.now(timezone.utc)
    exception = AccessException(
        user_id=student.id,
        action="allow",
        valid_from=now - timedelta(minutes=5),
        valid_until=now + timedelta(minutes=10),
        reason="Test exception",
    )
    db_session.add(exception)
    db_session.flush()
    
    # Tester la décision
    result = evaluate_access(db_session, student, now)
    
    assert result["allowed"] is True
    assert result["reason"] == "temporary_exception_allowed"


def test_exception_deny(db_session):
    """Test d'une exception DENY."""
    # Créer la structure avec créneau
    program = Program(code="TEST-PROG", name="Test Program")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    group = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    student = User(
        matricule="STU-001",
        password_hash=hash_password("testpassword123"),
        user_type="student",
        status="active",
        group_id=group.id,
    )
    db_session.add(student)
    db_session.flush()
    
    course = Course(code="TEST101", name="Test Course")
    db_session.add(course)
    db_session.flush()
    
    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        weekday=0,
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
        status="active",
    )
    db_session.add(entry)
    db_session.flush()
    
    # Créer une exception deny
    now = datetime.now(timezone.utc)
    exception = AccessException(
        user_id=student.id,
        action="deny",
        valid_from=now - timedelta(minutes=5),
        valid_until=now + timedelta(minutes=10),
        reason="Test deny",
    )
    db_session.add(exception)
    db_session.flush()
    
    # Tester pendant le créneau (lundi 10:30 UTC)
    test_time = datetime(2026, 11, 10, 10, 30, tzinfo=timezone.utc)
    result = evaluate_access(db_session, student, test_time)
    
    assert result["allowed"] is False
    assert result["reason"] == "temporary_exception_denied"


def test_session_lifecycle(db_session):
    """Test du cycle de vie d'une session."""
    # Créer un utilisateur
    user = User(
        matricule="STU-001",
        password_hash=hash_password("testpassword123"),
        user_type="student",
        status="active",
    )
    db_session.add(user)
    db_session.flush()
    
    # Créer une session
    session = AccessSession(
        user_id=user.id,
        status="pending",
        decision="allowed",
        network_result="unconfirmed",
        client_ip="192.168.1.100",
        mac_address="AA:BB:CC:DD:EE:FF",
    )
    db_session.add(session)
    db_session.flush()
    
    # Vérifier la création
    retrieved = db_session.get(AccessSession, session.id)
    assert retrieved.user_id == user.id
    assert retrieved.status == "pending"
    
    # Mettre à jour la session
    retrieved.status = "active"
    retrieved.network_result = "confirmed"
    retrieved.router_ref = "mock-ref-123"
    db_session.flush()
    
    # Vérifier la mise à jour
    db_session.expire_all()
    updated = db_session.get(AccessSession, session.id)
    assert updated.status == "active"
    assert updated.network_result == "confirmed"
    assert updated.router_ref == "mock-ref-123"
    
    # Créer un événement d'audit
    event = AccessEvent(
        user_id=user.id,
        session_id=session.id,
        event_type="session_created",
        result="success",
        reason="test",
    )
    db_session.add(event)
    db_session.flush()
    
    # Vérifier l'événement
    retrieved_event = db_session.get(AccessEvent, event.id)
    assert retrieved_event.user_id == user.id
    assert retrieved_event.session_id == session.id
    assert retrieved_event.event_type == "session_created"


def test_cascade_delete_program(db_session):
    """Test du CASCADE delete sur programme."""
    # Créer la structure
    program = Program(code="TEST-PROG", name="Test Program")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    group = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    # Supprimer le programme
    db_session.delete(program)
    db_session.flush()
    
    # Vérifier que le niveau est supprimé (CASCADE)
    assert db_session.get(Level, level.id) is None
    
    # Vérifier que le groupe est supprimé (CASCADE)
    assert db_session.get(Group, group.id) is None


def test_unique_constraint_group(db_session):
    """Test de la contrainte unique sur groupe."""
    program = Program(code="TEST-PROG", name="Test Program")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    group1 = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group1)
    db_session.flush()
    
    # Tenter de créer un groupe identique
    group2 = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group2)
    
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_foreign_key_constraint_user_group(db_session):
    """Test de la contrainte foreign key sur user.group_id."""
    # Créer un utilisateur avec un group_id inexistant
    user = User(
        matricule="STU-001",
        password_hash=hash_password("testpassword123"),
        user_type="student",
        status="active",
        group_id=99999,  # ID inexistant
    )
    db_session.add(user)
    
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_create_teacher(db_session):
    """Test de création d'un enseignant sur PostgreSQL."""
    teacher = Teacher(
        matricule="ENS-PG-001",
        first_name="Jean",
        last_name="Dupont",
        email="jean.dupont@univ.edu"
    )
    db_session.add(teacher)
    db_session.flush()
    
    retrieved = db_session.get(Teacher, teacher.id)
    assert retrieved.matricule == "ENS-PG-001"
    assert retrieved.email == "jean.dupont@univ.edu"


def test_teacher_unique_matricule(db_session):
    """Test de la contrainte unique sur matricule."""
    teacher1 = Teacher(
        matricule="ENS-PG-001",
        first_name="Jean",
        last_name="Dupont",
        email="jean.dupont@univ.edu"
    )
    db_session.add(teacher1)
    db_session.flush()
    
    teacher2 = Teacher(
        matricule="ENS-PG-001",
        first_name="Marie",
        last_name="Martin",
        email="marie.martin@univ.edu"
    )
    db_session.add(teacher2)
    
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_teacher_unique_email(db_session):
    """Test de la contrainte unique sur email."""
    teacher1 = Teacher(
        matricule="ENS-PG-001",
        first_name="Jean",
        last_name="Dupont",
        email="jean.dupont@univ.edu"
    )
    db_session.add(teacher1)
    db_session.flush()
    
    teacher2 = Teacher(
        matricule="ENS-PG-002",
        first_name="Marie",
        last_name="Martin",
        email="jean.dupont@univ.edu"
    )
    db_session.add(teacher2)
    
    with pytest.raises(IntegrityError):
        db_session.flush()


def test_teacher_restrict_constraint(db_session):
    """Test de la contrainte RESTRICT sur teacher_id lors de la suppression."""
    teacher = Teacher(
        matricule="ENS-PG-001",
        first_name="Jean",
        last_name="Dupont",
        email="jean.dupont@univ.edu"
    )
    db_session.add(teacher)
    db_session.flush()
    
    course = Course(
        code="INF101",
        name="Informatique",
        teacher_id=teacher.id
    )
    db_session.add(course)
    db_session.flush()
    
    # Tenter de supprimer l'enseignant référencé
    db_session.delete(teacher)
    
    with pytest.raises(IntegrityError):
        db_session.flush()
    
    db_session.rollback()


def test_course_teacher_nullable(db_session):
    """Test que teacher_id est nullable sur PostgreSQL."""
    course = Course(code="INF101", name="Informatique")
    db_session.add(course)
    db_session.flush()
    
    retrieved = db_session.get(Course, course.id)
    assert retrieved.teacher_id is None

