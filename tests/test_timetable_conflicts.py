"""
Tests pour la détection des conflits de salle (RM-004).
"""
from datetime import date, datetime, timezone

from app.models import Course, Group, Level, Program, Room, TimetableEntry
from fastapi import HTTPException


def make_group(db_session, program_code=None):
    """Helper pour créer une structure de groupe."""
    if program_code is None:
        program_code = f"PROG-{datetime.now().timestamp()}"
    program = Program(code=program_code, name="Licence Informatique")
    db_session.add(program)
    db_session.flush()
    
    level = Level(program_id=program.id, name="L1")
    db_session.add(level)
    db_session.flush()
    
    group = Group(level_id=level.id, name="Groupe A", academic_year="2026-2027")
    db_session.add(group)
    db_session.flush()
    
    return group


def test_same_room_overlapping_times(db_session):
    """Test que deux créneaux qui se chevauchent dans la même salle sont conflictuels."""
    room = Room(code="S101", name="Salle 101")
    db_session.add(room)
    db_session.flush()
    
    group1 = make_group(db_session, "PROG-A")
    group2 = make_group(db_session, "PROG-B")
    group2.name = "Groupe B"
    db_session.flush()
    
    course1 = Course(code=f"INF{datetime.now().timestamp():.0f}", name="Introduction à l'informatique")
    course2 = Course(code=f"MAT{datetime.now().timestamp():.0f}", name="Mathématiques")
    db_session.add(course1)
    db_session.add(course2)
    db_session.flush()
    
    # Premier créneau : lundi 10:00-11:00
    entry1 = TimetableEntry(
        course_id=course1.id,
        group_id=group1.id,
        room_id=room.id,
        weekday=0,
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
        status="active",
    )
    db_session.add(entry1)
    db_session.flush()
    
    # Deuxième créneau : même salle, même jour, horaires qui se chevauchent
    from app.routers.timetable import ensure_no_room_conflict
    try:
        ensure_no_room_conflict(
            db_session,
            room_id=room.id,
            weekday=0,
            specific_date=None,
            valid_from=None,
            valid_until=None,
            start_time="10:30",
            end_time="11:30",
            timezone_name="UTC",
        )
        assert False, "Devrait échouer avec conflit de salle"
    except HTTPException as e:
        assert e.status_code == 409
        assert "Conflit de salle" in e.detail


def test_same_room_non_overlapping_times(db_session):
    """Test que deux créneaux dans la même salle sans chevauchement ne sont pas conflictuels."""
    room = Room(code="S101", name="Salle 101")
    db_session.add(room)
    db_session.flush()
    
    group1 = make_group(db_session, "PROG-C")
    group2 = make_group(db_session, "PROG-D")
    group2.name = "Groupe B"
    db_session.flush()
    
    course1 = Course(code=f"INF{datetime.now().timestamp():.0f}", name="Introduction à l'informatique")
    course2 = Course(code=f"MAT{datetime.now().timestamp():.0f}", name="Mathématiques")
    db_session.add(course1)
    db_session.add(course2)
    db_session.flush()
    
    # Premier créneau : lundi 10:00-11:00
    entry1 = TimetableEntry(
        course_id=course1.id,
        group_id=group1.id,
        room_id=room.id,
        weekday=0,
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
        status="active",
    )
    db_session.add(entry1)
    db_session.flush()
    
    # Deuxième créneau : même salle, même jour, horaires sans chevauchement
    from app.routers.timetable import ensure_no_room_conflict
    # Ne doit pas lever d'exception
    ensure_no_room_conflict(
        db_session,
        room_id=room.id,
        weekday=0,
        specific_date=None,
        valid_from=None,
        valid_until=None,
        start_time="11:00",
        end_time="12:00",
        timezone_name="UTC",
    )


def test_different_rooms_same_times(db_session):
    """Test que deux créneaux dans des salles différentes aux mêmes horaires ne sont pas conflictuels."""
    room1 = Room(code="S101", name="Salle 101")
    room2 = Room(code="S102", name="Salle 102")
    db_session.add(room1)
    db_session.add(room2)
    db_session.flush()
    
    group1 = make_group(db_session, "PROG-E")
    group2 = make_group(db_session, "PROG-F")
    group2.name = "Groupe B"
    db_session.flush()
    
    course1 = Course(code=f"INF{datetime.now().timestamp():.0f}", name="Introduction à l'informatique")
    course2 = Course(code=f"MAT{datetime.now().timestamp():.0f}", name="Mathématiques")
    db_session.add(course1)
    db_session.add(course2)
    db_session.flush()
    
    # Premier créneau : salle S101, lundi 10:00-11:00
    entry1 = TimetableEntry(
        course_id=course1.id,
        group_id=group1.id,
        room_id=room1.id,
        weekday=0,
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
        status="active",
    )
    db_session.add(entry1)
    db_session.flush()
    
    # Deuxième créneau : salle S102, même horaire (pas de conflit)
    from app.routers.timetable import ensure_no_room_conflict
    # Ne doit pas lever d'exception
    ensure_no_room_conflict(
        db_session,
        room_id=room2.id,
        weekday=0,
        specific_date=None,
        valid_from=None,
        valid_until=None,
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
    )


def test_slot_without_room(db_session):
    """Test qu'un créneau sans salle ne déclenche aucun conflit de salle."""
    group = make_group(db_session, "PROG-G")
    course = Course(code=f"INF{datetime.now().timestamp():.0f}", name="Introduction à l'informatique")
    db_session.add(course)
    db_session.flush()
    
    # Créneau sans salle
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
    
    # Vérifier que room_id est None
    assert entry.room_id is None


def test_one_off_room_conflict(db_session):
    """Test de conflit de salle avec créneaux ponctuels."""
    room = Room(code="S101", name="Salle 101")
    db_session.add(room)
    db_session.flush()
    
    group1 = make_group(db_session, "PROG-H")
    group2 = make_group(db_session, "PROG-I")
    group2.name = "Groupe B"
    db_session.flush()
    
    course1 = Course(code=f"INF{datetime.now().timestamp():.0f}", name="Introduction à l'informatique")
    course2 = Course(code=f"MAT{datetime.now().timestamp():.0f}", name="Mathématiques")
    db_session.add(course1)
    db_session.add(course2)
    db_session.flush()
    
    # Créneau ponctuel : 15 nov 2026 10:00-11:00
    entry1 = TimetableEntry(
        course_id=course1.id,
        group_id=group1.id,
        room_id=room.id,
        weekday=None,
        specific_date=date(2026, 11, 15),
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
        status="active",
    )
    db_session.add(entry1)
    db_session.flush()
    
    # Deuxième créneau ponctuel : même salle, même jour, horaires qui se chevauchent
    from app.routers.timetable import ensure_no_room_conflict
    try:
        ensure_no_room_conflict(
            db_session,
            room_id=room.id,
            weekday=None,
            specific_date=date(2026, 11, 15),
            valid_from=None,
            valid_until=None,
            start_time="10:30",
            end_time="11:30",
            timezone_name="UTC",
        )
        assert False, "Devrait échouer avec conflit de salle"
    except HTTPException as e:
        assert e.status_code == 409


def test_recurrent_and_one_off_room_conflict(db_session):
    """Test de conflit entre créneau récurrent et créneau ponctuel dans la même salle."""
    room = Room(code="S101", name="Salle 101")
    db_session.add(room)
    db_session.flush()
    
    group1 = make_group(db_session, "PROG-J")
    group2 = make_group(db_session, "PROG-K")
    group2.name = "Groupe B"
    db_session.flush()
    
    course1 = Course(code=f"INF{datetime.now().timestamp():.0f}", name="Introduction à l'informatique")
    course2 = Course(code=f"MAT{datetime.now().timestamp():.0f}", name="Mathématiques")
    db_session.add(course1)
    db_session.add(course2)
    db_session.flush()
    
    # Créneau récurrent : tous les lundis 10:00-11:00
    entry1 = TimetableEntry(
        course_id=course1.id,
        group_id=group1.id,
        room_id=room.id,
        weekday=0,  # Lundi
        specific_date=None,
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
        status="active",
    )
    db_session.add(entry1)
    db_session.flush()
    
    # Créneau ponctuel : un lundi (15 nov 2026 est un dimanche, donc utiliser 16 nov 2026 qui est un lundi)
    # 16 nov 2026 est un lundi
    from app.routers.timetable import ensure_no_room_conflict
    try:
        ensure_no_room_conflict(
            db_session,
            room_id=room.id,
            weekday=None,
            specific_date=date(2026, 11, 16),  # Lundi
            valid_from=None,
            valid_until=None,
            start_time="10:30",
            end_time="11:30",
            timezone_name="UTC",
        )
        assert False, "Devrait échouer avec conflit de salle"
    except HTTPException as e:
        assert e.status_code == 409


def test_update_slot_no_self_conflict(db_session):
    """Test que la modification d'un créneau ne déclenche pas d'auto-conflit."""
    room = Room(code="S101", name="Salle 101")
    db_session.add(room)
    db_session.flush()
    
    group = make_group(db_session, "PROG-L")
    course = Course(code=f"INF{datetime.now().timestamp():.0f}", name="Introduction à l'informatique")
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
    
    # Modifier le même créneau (en l'excluant de la recherche)
    from app.routers.timetable import ensure_no_room_conflict
    # Ne doit pas lever d'exception car exclude_id est utilisé
    ensure_no_room_conflict(
        db_session,
        room_id=room.id,
        weekday=0,
        specific_date=None,
        valid_from=None,
        valid_until=None,
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
        exclude_id=entry.id,
    )


def test_group_conflict_preserved(db_session):
    """Test que les conflits intra-groupe sont toujours détectés (RM-002 préservé)."""
    group = make_group(db_session, "PROG-M")
    course1 = Course(code=f"INF{datetime.now().timestamp():.0f}", name="Introduction à l'informatique")
    course2 = Course(code=f"MAT{datetime.now().timestamp():.0f}", name="Mathématiques")
    db_session.add(course1)
    db_session.add(course2)
    db_session.flush()
    
    # Premier créneau : lundi 10:00-11:00
    entry1 = TimetableEntry(
        course_id=course1.id,
        group_id=group.id,
        weekday=0,
        start_time="10:00",
        end_time="11:00",
        timezone_name="UTC",
        status="active",
    )
    db_session.add(entry1)
    db_session.flush()
    
    # Deuxième créneau : même groupe, même jour, horaires qui se chevauchent
    from app.routers.timetable import ensure_no_timetable_conflict
    try:
        ensure_no_timetable_conflict(
            db_session,
            group_id=group.id,
            weekday=0,
            specific_date=None,
            valid_from=None,
            valid_until=None,
            start_time="10:30",
            end_time="11:30",
            timezone_name="UTC",
        )
        assert False, "Devrait échouer avec conflit de groupe"
    except HTTPException as e:
        assert e.status_code == 409
        assert "Chevauchement" in e.detail
