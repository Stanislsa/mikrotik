"""
Tests d'intégration PostgreSQL pour les salles et enseignants.

Ces tests utilisent PostgreSQL réel (via TEST_DATABASE_URL) et vérifient
les contraintes, relations et transactions spécifiques aux salles et enseignants.
"""
import os
from datetime import date

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Course, Group, Level, Program, Room, Teacher, TimetableEntry

pytestmark = pytest.mark.skipif(
    not os.environ.get("TEST_DATABASE_URL", "").startswith("postgresql"),
    reason="Requires an isolated PostgreSQL test database",
)


def test_delete_teacher_referenced_integrity_error(db_session):
    """Test que la suppression d'un enseignant référencé par un cours échoue avec IntegrityError."""
    teacher = Teacher(
        matricule="TCHR-001",
        first_name="Jean",
        last_name="Dupont",
        email="jean.dupont@example.com",
        status="active",
    )
    db_session.add(teacher)
    db_session.flush()

    course = Course(
        code="COURSE-001",
        name="Mathématiques",
        teacher_id=teacher.id,
    )
    db_session.add(course)
    db_session.flush()

    sp = db_session.begin_nested()
    try:
        db_session.delete(teacher)
        db_session.flush()
        pytest.fail("IntegrityError should have been raised")
    except IntegrityError:
        sp.rollback()
    finally:
        sp.close()


def test_delete_room_referenced_integrity_error(db_session):
    """Test que la suppression d'une salle référencée par un créneau échoue avec IntegrityError."""
    room = Room(
        code="SALLE-001",
        name="Salle A",
        capacity=30,
        status="active",
    )
    db_session.add(room)
    db_session.flush()

    program = Program(code="PROG-001", name="Programme Test")
    db_session.add(program)
    db_session.flush()

    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()

    group = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()

    course = Course(code="COURSE-001", name="Mathématiques")
    db_session.add(course)
    db_session.flush()

    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        room_id=room.id,
        weekday=1,
        start_time="10:00",
        end_time="11:00",
        status="active",
    )
    db_session.add(entry)
    db_session.flush()

    sp = db_session.begin_nested()
    try:
        db_session.delete(room)
        db_session.flush()
        pytest.fail("IntegrityError should have been raised")
    except IntegrityError:
        sp.rollback()
    finally:
        sp.close()


def test_room_code_unique(db_session):
    """Test que le code de salle est unique."""
    room1 = Room(
        code="SALLE-001",
        name="Salle A",
        capacity=30,
        status="active",
    )
    db_session.add(room1)
    db_session.flush()

    sp = db_session.begin_nested()
    try:
        room2 = Room(
            code="SALLE-001",
            name="Salle B",
            capacity=25,
            status="active",
        )
        db_session.add(room2)
        db_session.flush()
        pytest.fail("IntegrityError should have been raised")
    except IntegrityError:
        sp.rollback()
    finally:
        sp.close()


def test_teacher_matricule_unique(db_session):
    """Test que le matricule d'enseignant est unique."""
    teacher1 = Teacher(
        matricule="TCHR-001",
        first_name="Jean",
        last_name="Dupont",
        email="jean.dupont@example.com",
        status="active",
    )
    db_session.add(teacher1)
    db_session.flush()

    sp = db_session.begin_nested()
    try:
        teacher2 = Teacher(
            matricule="TCHR-001",
            first_name="Marie",
            last_name="Martin",
            email="marie.martin@example.com",
            status="active",
        )
        db_session.add(teacher2)
        db_session.flush()
        pytest.fail("IntegrityError should have been raised")
    except IntegrityError:
        sp.rollback()
    finally:
        sp.close()


def test_teacher_email_unique(db_session):
    """Test que l'email d'enseignant est unique."""
    teacher1 = Teacher(
        matricule="TCHR-001",
        first_name="Jean",
        last_name="Dupont",
        email="jean.dupont@example.com",
        status="active",
    )
    db_session.add(teacher1)
    db_session.flush()

    sp = db_session.begin_nested()
    try:
        teacher2 = Teacher(
            matricule="TCHR-002",
            first_name="Marie",
            last_name="Martin",
            email="jean.dupont@example.com",
            status="active",
        )
        db_session.add(teacher2)
        db_session.flush()
        pytest.fail("IntegrityError should have been raised")
    except IntegrityError:
        sp.rollback()
    finally:
        sp.close()


def test_room_conflict_consecutive_accepted(db_session):
    """Test que deux créneaux consécutifs (10:00-11:00 / 11:00-12:00) dans la même salle sont acceptés."""
    from app.routers.timetable import ensure_no_room_conflict

    room = Room(
        code="SALLE-001",
        name="Salle A",
        capacity=30,
        status="active",
    )
    db_session.add(room)
    db_session.flush()

    program = Program(code="PROG-001", name="Programme Test")
    db_session.add(program)
    db_session.flush()

    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()

    group1 = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group1)
    db_session.flush()

    group2 = Group(level_id=level.id, name="B", academic_year="2026-2027")
    db_session.add(group2)
    db_session.flush()

    course1 = Course(code="COURSE-001", name="Mathématiques")
    db_session.add(course1)
    db_session.flush()

    course2 = Course(code="COURSE-002", name="Physique")
    db_session.add(course2)
    db_session.flush()

    entry1 = TimetableEntry(
        course_id=course1.id,
        group_id=group1.id,
        room_id=room.id,
        weekday=1,
        start_time="10:00",
        end_time="11:00",
        status="active",
    )
    db_session.add(entry1)
    db_session.flush()

    ensure_no_room_conflict(
        db_session,
        room_id=room.id,
        weekday=1,
        specific_date=None,
        valid_from=None,
        valid_until=None,
        start_time="11:00",
        end_time="12:00",
        timezone_name="Africa/Abidjan",
    )


def test_room_conflict_gap_accepted(db_session):
    """Test que deux créneaux 10:00-11:00 / 11:03-12:00 dans la même salle sont acceptés (pas de marge RM-002)."""
    from app.routers.timetable import ensure_no_room_conflict

    room = Room(
        code="SALLE-001",
        name="Salle A",
        capacity=30,
        status="active",
    )
    db_session.add(room)
    db_session.flush()

    program = Program(code="PROG-001", name="Programme Test")
    db_session.add(program)
    db_session.flush()

    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()

    group1 = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group1)
    db_session.flush()

    group2 = Group(level_id=level.id, name="B", academic_year="2026-2027")
    db_session.add(group2)
    db_session.flush()

    course1 = Course(code="COURSE-001", name="Mathématiques")
    db_session.add(course1)
    db_session.flush()

    course2 = Course(code="COURSE-002", name="Physique")
    db_session.add(course2)
    db_session.flush()

    entry1 = TimetableEntry(
        course_id=course1.id,
        group_id=group1.id,
        room_id=room.id,
        weekday=1,
        start_time="10:00",
        end_time="11:00",
        status="active",
    )
    db_session.add(entry1)
    db_session.flush()

    ensure_no_room_conflict(
        db_session,
        room_id=room.id,
        weekday=1,
        specific_date=None,
        valid_from=None,
        valid_until=None,
        start_time="11:03",
        end_time="12:00",
        timezone_name="Africa/Abidjan",
    )


def test_room_conflict_overlap_rejected(db_session):
    """Test que deux créneaux 10:00-11:00 / 10:30-11:30 dans la même salle sont rejetés (409)."""
    from app.routers.timetable import ensure_no_room_conflict

    room = Room(
        code="SALLE-001",
        name="Salle A",
        capacity=30,
        status="active",
    )
    db_session.add(room)
    db_session.flush()

    program = Program(code="PROG-001", name="Programme Test")
    db_session.add(program)
    db_session.flush()

    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()

    group1 = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group1)
    db_session.flush()

    group2 = Group(level_id=level.id, name="B", academic_year="2026-2027")
    db_session.add(group2)
    db_session.flush()

    course1 = Course(code="COURSE-001", name="Mathématiques")
    db_session.add(course1)
    db_session.flush()

    course2 = Course(code="COURSE-002", name="Physique")
    db_session.add(course2)
    db_session.flush()

    entry1 = TimetableEntry(
        course_id=course1.id,
        group_id=group1.id,
        room_id=room.id,
        weekday=1,
        start_time="10:00",
        end_time="11:00",
        status="active",
    )
    db_session.add(entry1)
    db_session.flush()

    with pytest.raises(HTTPException) as exc:
        ensure_no_room_conflict(
            db_session,
            room_id=room.id,
            weekday=1,
            specific_date=None,
            valid_from=None,
            valid_until=None,
            start_time="10:30",
            end_time="11:30",
            timezone_name="Africa/Abidjan",
        )
    assert exc.value.status_code == 409
    assert "Conflit de salle" in exc.value.detail


def test_room_id_null_ignored_by_conflict_check(db_session):
    """Test qu'un créneau sans salle (room_id NULL) est ignoré par ensure_no_room_conflict."""
    from app.routers.timetable import ensure_no_room_conflict

    program = Program(code="PROG-001", name="Programme Test")
    db_session.add(program)
    db_session.flush()

    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()

    group = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()

    course = Course(code="COURSE-001", name="Mathématiques")
    db_session.add(course)
    db_session.flush()

    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        room_id=None,
        weekday=1,
        start_time="10:00",
        end_time="11:00",
        status="active",
    )
    db_session.add(entry)
    db_session.flush()

    ensure_no_room_conflict(
        db_session,
        room_id=None,
        weekday=1,
        specific_date=None,
        valid_from=None,
        valid_until=None,
        start_time="10:00",
        end_time="11:00",
        timezone_name="Africa/Abidjan",
    )


def test_room_conflict_exclude_id_no_self_conflict(db_session):
    """Test que la modification d'un créneau ne déclenche pas d'auto-conflit (exclude_id)."""
    from app.routers.timetable import ensure_no_room_conflict

    room = Room(
        code="SALLE-001",
        name="Salle A",
        capacity=30,
        status="active",
    )
    db_session.add(room)
    db_session.flush()

    program = Program(code="PROG-001", name="Programme Test")
    db_session.add(program)
    db_session.flush()

    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()

    group = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()

    course = Course(code="COURSE-001", name="Mathématiques")
    db_session.add(course)
    db_session.flush()

    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        room_id=room.id,
        weekday=1,
        start_time="10:00",
        end_time="11:00",
        status="active",
    )
    db_session.add(entry)
    db_session.flush()

    ensure_no_room_conflict(
        db_session,
        room_id=room.id,
        weekday=1,
        specific_date=None,
        valid_from=None,
        valid_until=None,
        start_time="10:00",
        end_time="11:00",
        timezone_name="Africa/Abidjan",
        exclude_id=entry.id,
    )


def test_api_delete_room_referenced_409(db_session):
    """Test API DELETE /api/admin/rooms/{id} d'une salle référencée = 409."""
    from app.core.security import hash_password
    from app.models.user import User
    from app.routers.rooms import delete_room
    from fastapi import Depends

    room = Room(
        code="SALLE-001",
        name="Salle A",
        capacity=30,
        status="active",
    )
    db_session.add(room)
    db_session.flush()

    program = Program(code="PROG-001", name="Programme Test")
    db_session.add(program)
    db_session.flush()

    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()

    group = Group(level_id=level.id, name="A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()

    course = Course(code="COURSE-001", name="Mathématiques")
    db_session.add(course)
    db_session.flush()

    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        room_id=room.id,
        weekday=1,
        start_time="10:00",
        end_time="11:00",
        status="active",
    )
    db_session.add(entry)
    db_session.flush()

    admin_user = User(
        matricule="ADMIN",
        password_hash=hash_password("admin123"),
        first_name="Admin",
        last_name="User",
        user_type="admin",
        status="active",
    )
    db_session.add(admin_user)
    db_session.flush()

    with pytest.raises(HTTPException) as exc:
        delete_room(
            room_id=room.id,
            actor=admin_user,
            db=db_session,
        )
    assert exc.value.status_code == 409
    assert "référencée" in exc.value.detail


def test_api_delete_room_unreferenced_200(db_session):
    """Test API DELETE /api/admin/rooms/{id} d'une salle non référencée = 200."""
    from app.core.security import hash_password
    from app.models.user import User
    from app.routers.rooms import delete_room

    room = Room(
        code="SALLE-001",
        name="Salle A",
        capacity=30,
        status="active",
    )
    db_session.add(room)
    db_session.flush()

    admin_user = User(
        matricule="ADMIN",
        password_hash=hash_password("admin123"),
        first_name="Admin",
        last_name="User",
        user_type="admin",
        status="active",
    )
    db_session.add(admin_user)
    db_session.flush()

    result = delete_room(
        room_id=room.id,
        actor=admin_user,
        db=db_session,
    )
    assert result["id"] == room.id
    assert db_session.get(Room, room.id) is None


def test_api_delete_teacher_referenced_409(db_session):
    """Test API DELETE /api/admin/teachers/{id} d'un enseignant référencé = 409."""
    from app.core.security import hash_password
    from app.models.user import User
    from app.routers.teachers import delete_teacher

    teacher = Teacher(
        matricule="TCHR-001",
        first_name="Jean",
        last_name="Dupont",
        email="jean.dupont@example.com",
        status="active",
    )
    db_session.add(teacher)
    db_session.flush()

    course = Course(
        code="COURSE-001",
        name="Mathématiques",
        teacher_id=teacher.id,
    )
    db_session.add(course)
    db_session.flush()

    admin_user = User(
        matricule="ADMIN",
        password_hash=hash_password("admin123"),
        first_name="Admin",
        last_name="User",
        user_type="admin",
        status="active",
    )
    db_session.add(admin_user)
    db_session.flush()

    with pytest.raises(HTTPException) as exc:
        delete_teacher(
            teacher_id=teacher.id,
            actor=admin_user,
            db=db_session,
        )
    assert exc.value.status_code == 409
    assert "référencé" in exc.value.detail

    assert db_session.get(Teacher, teacher.id) is not None


def test_api_delete_teacher_unreferenced_200(db_session):
    """Test API DELETE /api/admin/teachers/{id} d'un enseignant non référencé = 200."""
    from app.core.security import hash_password
    from app.models.user import User
    from app.routers.teachers import delete_teacher

    teacher = Teacher(
        matricule="TCHR-001",
        first_name="Jean",
        last_name="Dupont",
        email="jean.dupont@example.com",
        status="active",
    )
    db_session.add(teacher)
    db_session.flush()

    admin_user = User(
        matricule="ADMIN",
        password_hash=hash_password("admin123"),
        first_name="Admin",
        last_name="User",
        user_type="admin",
        status="active",
    )
    db_session.add(admin_user)
    db_session.flush()

    result = delete_teacher(
        teacher_id=teacher.id,
        actor=admin_user,
        db=db_session,
    )
    assert result["id"] == teacher.id
    assert db_session.get(Teacher, teacher.id) is None


def test_capacity_gt_0_refused_422(db_session):
    """Test qu'une capacité <= 0 est refusée par le schéma Pydantic (422)."""
    from app.schemas.room import RoomCreate
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        RoomCreate(code="SALLE-001", name="Salle A", capacity=-10)

    with pytest.raises(ValidationError):
        RoomCreate(code="SALLE-001", name="Salle A", capacity=0)

    room = RoomCreate(code="SALLE-001", name="Salle A", capacity=30)
    assert room.capacity == 30

    room = RoomCreate(code="SALLE-002", name="Salle B", capacity=None)
    assert room.capacity is None
