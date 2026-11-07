"""
Routeur pour la gestion de l'emploi du temps.
"""
from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.models.course import Course, TimetableEntry
from app.models.academic import Group
from app.schemas.course import TimetableCreate, TimetableUpdate
from app.routers.common import event, current_user, schedule_editor, revoke_ineligible_group_sessions

admin = APIRouter(prefix="/api/admin/timetable", tags=["timetable"])


def ensure_no_timetable_conflict(db: Session, *, group_id: int, weekday: int | None, specific_date: date | None, valid_from: date | None, valid_until: date | None, start_time: str, end_time: str, timezone_name: str, exclude_id: int | None = None):
    """Vérifie qu'il n'y a pas de chevauchement avec les créneaux existants."""
    query = db.query(TimetableEntry).filter_by(group_id=group_id, status="active")
    if exclude_id is not None:
        query = query.filter(TimetableEntry.id != exclude_id)
    for existing in query.all():
        if existing.timezone_name != timezone_name:
            raise HTTPException(422, "Les créneaux d'un même groupe doivent utiliser le même fuseau")
        times_overlap = start_time < existing.end_time and existing.start_time < end_time
        if not times_overlap:
            continue
        if specific_date is not None:
            if existing.specific_date == specific_date:
                raise HTTPException(409, "Chevauchement avec un créneau ponctuel actif du groupe")
            occurs = existing.specific_date is None and existing.weekday == specific_date.weekday() and (existing.valid_from is None or specific_date >= existing.valid_from) and (existing.valid_until is None or specific_date <= existing.valid_until)
            if occurs:
                raise HTTPException(409, "Chevauchement avec un créneau récurrent actif du groupe")
            continue
        if existing.specific_date is not None:
            occurs = existing.specific_date.weekday() == weekday and (valid_from is None or existing.specific_date >= valid_from) and (valid_until is None or existing.specific_date <= valid_until)
            if occurs:
                raise HTTPException(409, "Chevauchement avec un créneau ponctuel actif du groupe")
            continue
        periods_overlap = (valid_from is None or existing.valid_until is None or valid_from <= existing.valid_until) and (existing.valid_from is None or valid_until is None or existing.valid_from <= valid_until)
        if weekday == existing.weekday and periods_overlap:
            raise HTTPException(409, "Chevauchement avec un créneau récurrent actif du groupe")


@admin.post("", status_code=201)
def create_timetable(data: TimetableCreate, actor: User = Depends(schedule_editor), db: Session = Depends(get_db)):
    """Crée un nouveau créneau horaire."""
    if not db.get(Course, data.course_id):
        raise HTTPException(422, "Cours introuvable")
    if not db.get(Group, data.group_id):
        raise HTTPException(422, "Groupe introuvable")
    if (data.weekday is None) == (data.specific_date is None):
        raise HTTPException(422, "Spécifier soit weekday soit specific_date, mais pas les deux")
    ensure_no_timetable_conflict(db, group_id=data.group_id, weekday=data.weekday, specific_date=data.specific_date, valid_from=data.valid_from, valid_until=data.valid_until, start_time=data.start_time, end_time=data.end_time, timezone_name=data.timezone_name)
    item = TimetableEntry(course_id=data.course_id, group_id=data.group_id, weekday=data.weekday, specific_date=data.specific_date, start_time=data.start_time, end_time=data.end_time, valid_from=data.valid_from, valid_until=data.valid_until, timezone_name=data.timezone_name, created_by=actor.id)
    db.add(item); db.flush(); event(db, "timetable_created", "success", f"{data.course_id}/{data.group_id}", actor_id=actor.id); db.commit()
    return {"id": item.id}


@admin.patch("/{entry_id}")
async def update_timetable(entry_id: int, data: TimetableUpdate, actor: User = Depends(schedule_editor), db: Session = Depends(get_db)):
    """Modifie un créneau horaire."""
    item = db.get(TimetableEntry, entry_id)
    if not item:
        raise HTTPException(404, "Créneau introuvable")
    values = data.model_dump(exclude_unset=True)
    if values.get("status") not in (None, "active", "disabled"):
        raise HTTPException(422, "Statut de créneau invalide")
    if any(key in values for key in ("start_time", "end_time", "weekday", "specific_date", "valid_from", "valid_until", "timezone_name")):
        ensure_no_timetable_conflict(db, group_id=item.group_id, weekday=values.get("weekday", item.weekday), specific_date=values.get("specific_date", item.specific_date), valid_from=values.get("valid_from", item.valid_from), valid_until=values.get("valid_until", item.valid_until), start_time=values.get("start_time", item.start_time), end_time=values.get("end_time", item.end_time), timezone_name=values.get("timezone_name", item.timezone_name), exclude_id=item.id)
    for key, value in values.items():
        setattr(item, key, value)
    if values.get("status") == "disabled":
        await revoke_ineligible_group_sessions(db, item.group_id, actor.id, "timetable_policy_changed")
    event(db, "timetable_updated", "success", ",".join(values), actor_id=actor.id)
    db.commit()
    return {"id": item.id, "status": item.status}
