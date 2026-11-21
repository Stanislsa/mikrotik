"""
Routeur pour la gestion des cours.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.teacher import Teacher
from app.models.user import User
from app.models.course import Course
from app.schemas.course import CourseCreate, CourseUpdate
from app.routers.common import event, current_user, admin_only

admin = APIRouter(prefix="/api/admin/courses", tags=["courses"])


@admin.get("")
def list_courses(_actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    return [{"id": x.id, "code": x.code, "name": x.name, "session_type": x.session_type, "teacher_id": x.teacher_id, "teacher_name": f"{x.teacher.first_name} {x.teacher.last_name}".strip() if x.teacher else None, "status": x.status} for x in db.query(Course).order_by(Course.code).all()]


@admin.post("", status_code=201)
def create_course(data: CourseCreate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Crée un nouveau cours."""
    if db.query(Course).filter_by(code=data.code.strip()).first():
        raise HTTPException(409, "Code de cours déjà utilisé")
    if data.teacher_id and not db.get(Teacher, data.teacher_id):
        raise HTTPException(422, "Enseignant introuvable")
    item = Course(code=data.code.strip()[:40], name=data.name.strip()[:160], session_type=data.session_type, teacher_id=data.teacher_id)
    db.add(item); db.flush(); event(db, "course_created", "success", item.code, actor_id=actor.id); db.commit()
    return {"id": item.id, "code": item.code, "name": item.name}


@admin.patch("/{course_id}")
async def update_course(course_id: int, data: CourseUpdate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Modifie un cours."""
    item = db.get(Course, course_id)
    if not item:
        raise HTTPException(404, "Cours introuvable")
    values = data.model_dump(exclude_unset=True)
    if values.get("status") not in (None, "active", "disabled"):
        raise HTTPException(422, "Statut de cours invalide")
    if values.get("teacher_id") is not None and not db.get(Teacher, values["teacher_id"]):
        raise HTTPException(422, "Enseignant introuvable")
    for key, value in values.items():
        setattr(item, key, value)
    event(db, "course_updated", "success", ",".join(values), actor_id=actor.id)
    db.commit()
    return {"id": item.id, "status": item.status}
