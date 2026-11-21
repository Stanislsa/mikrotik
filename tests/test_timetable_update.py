import asyncio
from datetime import date

import pytest
from fastapi import HTTPException

from app.models import Course, Group, Level, Program, TimetableEntry, User
from app.routers.timetable import update_timetable
from app.schemas.course import TimetableUpdate


def make_group(db, suffix):
    program = Program(code=f"UPD-{suffix}", name=f"Programme {suffix}")
    db.add(program)
    db.flush()
    level = Level(program_id=program.id, name="L1")
    db.add(level)
    db.flush()
    group = Group(level_id=level.id, name="Groupe A", academic_year="2026-2027")
    db.add(group)
    db.flush()
    return group


def test_update_timetable_can_change_group_course_and_recurrence(db_session):
    old_group = make_group(db_session, "A")
    new_group = make_group(db_session, "B")
    old_course = Course(code="UPD-C1", name="Cours initial")
    new_course = Course(code="UPD-C2", name="Cours modifié")
    actor = User(matricule="UPD-ADMIN", password_hash="unused", user_type="staff", status="active")
    db_session.add_all([old_course, new_course, actor])
    db_session.flush()
    entry = TimetableEntry(course_id=old_course.id, group_id=old_group.id, weekday=0, start_time="10:00", end_time="11:00", timezone_name="UTC", status="active")
    db_session.add(entry)
    db_session.flush()

    asyncio.run(update_timetable(entry.id, TimetableUpdate(course_id=new_course.id, group_id=new_group.id, weekday=None, specific_date=date(2026, 11, 20)), actor, db_session))

    assert entry.course_id == new_course.id
    assert entry.group_id == new_group.id
    assert entry.weekday is None
    assert entry.specific_date == date(2026, 11, 20)


def test_update_timetable_rejects_overlapping_group_schedule(db_session):
    group = make_group(db_session, "C")
    course = Course(code="UPD-C3", name="Cours")
    actor = User(matricule="UPD-ADMIN2", password_hash="unused", user_type="staff", status="active")
    db_session.add_all([course, actor])
    db_session.flush()
    first = TimetableEntry(course_id=course.id, group_id=group.id, weekday=1, start_time="10:00", end_time="11:00", timezone_name="UTC", status="active")
    second = TimetableEntry(course_id=course.id, group_id=group.id, weekday=2, start_time="12:00", end_time="13:00", timezone_name="UTC", status="active")
    db_session.add_all([first, second])
    db_session.flush()

    with pytest.raises(HTTPException) as error:
        asyncio.run(update_timetable(second.id, TimetableUpdate(weekday=1, start_time="10:30", end_time="11:30"), actor, db_session))

    assert error.value.status_code == 409
