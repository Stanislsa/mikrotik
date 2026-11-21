"""
Routeur pour la gestion des enseignants.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from app.core.database import get_db
from app.models.course import Course
from app.models.teacher import Teacher
from app.models.user import User
from app.schemas.teacher import TeacherCreate, TeacherUpdate
from app.routers.common import event, admin_only

admin = APIRouter(prefix="/api/admin/teachers", tags=["teachers"])


@admin.get("")
def list_teachers(q: str = "", limit: int = 100, offset: int = 0, user: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Liste les enseignants avec recherche et pagination."""
    query = db.query(Teacher)
    if q:
        query = query.filter(Teacher.matricule.ilike(f"%{q[:80]}%"))
    return [{"id": x.id, "matricule": x.matricule, "first_name": x.first_name, "last_name": x.last_name, "email": x.email, "status": x.status} for x in query.order_by(Teacher.matricule).offset(offset).limit(min(limit, 200)).all()]


@admin.post("", status_code=201)
def create_teacher(data: TeacherCreate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Crée un nouvel enseignant."""
    if db.query(Teacher).filter_by(matricule=data.matricule.strip()).first():
        raise HTTPException(409, "Matricule déjà utilisé")
    if db.query(Teacher).filter_by(email=data.email).first():
        raise HTTPException(409, "Email déjà utilisé")
    item = Teacher(matricule=data.matricule.strip(), first_name=data.first_name, last_name=data.last_name, email=data.email)
    db.add(item)
    try:
        db.flush()
        event(db, "teacher_created", "success", item.matricule, actor_id=actor.id)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Matricule ou email déjà utilisé")
    return {"id": item.id, "matricule": item.matricule}


@admin.patch("/{teacher_id}")
async def update_teacher(teacher_id: int, data: TeacherUpdate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Modifie un enseignant."""
    item = db.get(Teacher, teacher_id)
    if not item:
        raise HTTPException(404, "Enseignant introuvable")
    values = data.model_dump(exclude_unset=True)
    if values.get("status") not in (None, "active", "inactive"):
        raise HTTPException(422, "Statut invalide")
    if values.get("email") and db.query(Teacher).filter(Teacher.email == values["email"], Teacher.id != teacher_id).first():
        raise HTTPException(409, "Emaildéjà utilisé")
    for key, value in values.items():
        setattr(item, key, value)
    event(db, "teacher_updated", "success", ",".join(values), actor_id=actor.id)
    db.commit()
    return {"id": item.id, "status": item.status}


@admin.delete("/{teacher_id}")
def delete_teacher(teacher_id: int, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Supprime un enseignant."""
    teacher = db.get(Teacher, teacher_id)
    if not teacher:
        raise HTTPException(404, "Enseignant introuvable")
    # Vérifier si référencé par des cours
    if db.query(Course).filter_by(teacher_id=teacher_id).first():
        raise HTTPException(409, "Cet enseignant est référencé par un ou plusieurs cours")
    db.delete(teacher)
    event(db, "teacher_deleted", "success", str(teacher_id), actor_id=actor.id)
    db.commit()
    return {"id": teacher_id}
