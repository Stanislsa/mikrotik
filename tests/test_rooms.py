"""
Tests pour la gestion des salles (RM-004).
"""
from datetime import datetime, timezone

from app.models import Course, Group, Level, Program, Room, TimetableEntry
from app.models.user import now_utc


def test_create_room(db_session):
    """Test de création d'une salle."""
    room = Room(code="S101", name="Salle 101", capacity=50)
    db_session.add(room)
    db_session.flush()
    
    retrieved = db_session.get(Room, room.id)
    assert retrieved.code == "S101"
    assert retrieved.name == "Salle 101"
    assert retrieved.capacity == 50
    assert retrieved.status == "active"


def test_create_room_duplicate_code(db_session):
    """Test que le code de salle doit être unique."""
    room1 = Room(code="S101", name="Salle 101")
    db_session.add(room1)
    db_session.flush()
    
    room2 = Room(code="S101", name="Salle 102")
    db_session.add(room2)
    
    from sqlalchemy.exc import IntegrityError
    try:
        db_session.flush()
        assert False, "Devrait échouer avec IntegrityError"
    except IntegrityError:
        db_session.rollback()


def test_update_room(db_session):
    """Test de modification d'une salle."""
    room = Room(code="S101", name="Salle 101")
    db_session.add(room)
    db_session.flush()
    
    room.name = "Salle 101A"
    room.capacity = 60
    db_session.flush()
    
    retrieved = db_session.get(Room, room.id)
    assert retrieved.name == "Salle 101A"
    assert retrieved.capacity == 60


def test_delete_room_unreferenced(db_session):
    """Test de suppression d'une salle non référencée."""
    room = Room(code="S101", name="Salle 101")
    db_session.add(room)
    db_session.flush()
    
    room_id = room.id
    db_session.delete(room)
    db_session.flush()
    
    assert db_session.get(Room, room_id) is None


def test_delete_room_referenced(db_session):
    """Test qu'une salle référencée est liée à des créneaux (relation vérifiée)."""
    room = Room(code="S101", name="Salle 101")
    db_session.add(room)
    db_session.flush()
    
    # Créer un créneau avec cette salle
    program = Program(code="INF", name="Licence Informatique")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    group = Group(level_id=level.id, name="Groupe A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    course = Course(code="INF101", name="Introduction à l'informatique")
    db_session.add(course)
    db_session.flush()
    
    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        room_id=room.id,
        weekday=0,
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
        status="active",
    )
    db_session.add(entry)
    db_session.flush()
    
    # Vérifier que la relation existe
    retrieved_entry = db_session.get(TimetableEntry, entry.id)
    assert retrieved_entry.room_id == room.id
    assert retrieved_entry.room.code == "S101"
    
    # Note : La contrainte FK RESTRICT sera testée dans les tests PostgreSQL
    # SQLite n'applique pas les FK par défaut


def test_room_not_found(db_session):
    """Test qu'une salle inexistante renvoie None."""
    assert db_session.get(Room, 99999) is None


def test_list_rooms_pagination(db_session):
    """Test de pagination des salles."""
    for i in range(15):
        room = Room(code=f"S{i:03d}", name=f"Salle {i}")
        db_session.add(room)
    db_session.flush()
    
    all_rooms = db_session.query(Room).order_by(Room.code).all()
    assert len(all_rooms) == 15
    
    # Pagination
    page1 = db_session.query(Room).order_by(Room.code).offset(0).limit(10).all()
    assert len(page1) == 10
    assert page1[0].code == "S000"
    
    page2 = db_session.query(Room).order_by(Room.code).offset(10).limit(10).all()
    assert len(page2) == 5
    assert page2[0].code == "S010"


def test_timetable_with_room(db_session):
    """Test d'association d'une salle à un créneau."""
    room = Room(code="S101", name="Salle 101")
    db_session.add(room)
    db_session.flush()
    
    program = Program(code="INF", name="Licence Informatique")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    group = Group(level_id=level.id, name="Groupe A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    course = Course(code="INF101", name="Introduction à l'informatique")
    db_session.add(course)
    db_session.flush()
    
    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        room_id=room.id,
        weekday=0,
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
        status="active",
    )
    db_session.add(entry)
    db_session.flush()
    
    retrieved = db_session.get(TimetableEntry, entry.id)
    assert retrieved.room_id == room.id
    assert retrieved.room.code == "S101"


def test_timetable_without_room(db_session):
    """Test d'un créneau sans salle (room_id = NULL)."""
    program = Program(code="INF", name="Licence Informatique")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    group = Group(level_id=level.id, name="Groupe A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    course = Course(code="INF101", name="Introduction à l'informatique")
    db_session.add(course)
    db_session.flush()
    
    entry = TimetableEntry(
        course_id=course.id,
        group_id=group.id,
        room_id=None,
        weekday=0,
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
        status="active",
    )
    db_session.add(entry)
    db_session.flush()
    
    retrieved = db_session.get(TimetableEntry, entry.id)
    assert retrieved.room_id is None
    assert retrieved.room is None
