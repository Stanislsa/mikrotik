"""
Routeur pour la gestion des données académiques (programmes, niveaux, groupes).
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.models.academic import Group, Level, Program
from app.schemas.academic import GroupCreate, GroupUpdate, ProgramUpdate, LevelUpdate
from app.routers.common import event, current_user, admin_only, revoke_ineligible_group_sessions

admin = APIRouter(prefix="/api/admin", tags=["academic"])


@admin.get("/programs")
def list_programs(_actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    return [{"id": x.id, "code": x.code, "name": x.name, "status": x.status} for x in db.query(Program).order_by(Program.name).all()]


@admin.get("/levels")
def list_levels(_actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    return [{"id": x.id, "program_id": x.program_id, "program_name": x.program.name, "name": x.name, "status": x.status} for x in db.query(Level).join(Program).order_by(Program.name, Level.name).all()]


@admin.get("/groups")
def list_groups(_actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    return [{"id": x.id, "level_id": x.level_id, "level_name": x.level.name, "program_name": x.level.program.name, "name": x.name, "academic_year": x.academic_year, "status": x.status} for x in db.query(Group).join(Level).join(Program).order_by(Program.name, Level.name, Group.name).all()]


@admin.post("/programs", status_code=201)
def create_program(data: dict, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Crée un nouveau programme."""
    code, name = str(data.get("code", "")).strip(), str(data.get("name", "")).strip()
    if not code or not name:
        raise HTTPException(422, "Code et nom requis")
    if db.query(Program).filter(func.lower(Program.code) == code.lower()).first():
        raise HTTPException(409, "Code de formation déjà utilisé")
    item = Program(code=code[:40], name=name[:160])
    db.add(item); db.flush(); event(db, "program_created", "success", code, actor_id=actor.id); db.commit()
    return {"id": item.id, "code": item.code, "name": item.name}


@admin.patch("/programs/{program_id}")
async def update_program(program_id: int, data: ProgramUpdate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Modifie un programme."""
    item = db.get(Program, program_id)
    if not item:
        raise HTTPException(404, "Formation introuvable")
    values = data.model_dump(exclude_unset=True)
    if values.get("status") not in (None, "active", "disabled"):
        raise HTTPException(422, "Statut de formation invalide")
    if "name" in values and not values["name"].strip():
        raise HTTPException(422, "Le nom de formation est requis")
    for key, value in values.items():
        setattr(item, key, value.strip() if key == "name" else value)
    if values.get("status") == "disabled":
        group_ids = db.query(Group.id).join(Level, Group.level_id == Level.id).filter(Level.program_id == item.id).all()
        for (group_id,) in group_ids:
            await revoke_ineligible_group_sessions(db, group_id, actor.id, "program_policy_changed")
    event(db, "program_updated", "success", ",".join(values), actor_id=actor.id)
    db.commit()
    return {"id": item.id, "status": item.status}


@admin.post("/levels", status_code=201)
def create_level(data: dict, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Crée un nouveau niveau."""
    if not db.get(Program, data.get("program_id")) or not str(data.get("name", "")).strip():
        raise HTTPException(422, "Formation ou nom invalide")
    if db.query(Level).filter_by(program_id=data["program_id"], name=str(data["name"]).strip()).first():
        raise HTTPException(409, "Niveau déjà présent dans cette formation")
    item = Level(program_id=data["program_id"], name=str(data["name"]).strip()[:80])
    db.add(item); db.flush(); event(db, "level_created", "success", item.name, actor_id=actor.id); db.commit()
    return {"id": item.id, "name": item.name}


@admin.patch("/levels/{level_id}")
async def update_level(level_id: int, data: LevelUpdate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Modifie un niveau."""
    item = db.get(Level, level_id)
    if not item:
        raise HTTPException(404, "Niveau introuvable")
    values = data.model_dump(exclude_unset=True)
    if values.get("status") not in (None, "active", "disabled"):
        raise HTTPException(422, "Statut de niveau invalide")
    for key, value in values.items():
        setattr(item, key, value)
    if values.get("status") == "disabled":
        for group in item.groups:
            await revoke_ineligible_group_sessions(db, group.id, actor.id, "level_policy_changed")
    event(db, "level_updated", "success", ",".join(values), actor_id=actor.id)
    db.commit()
    return {"id": item.id, "status": item.status}


@admin.post("/groups", status_code=201)
def create_group(data: GroupCreate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Crée un nouveau groupe."""
    if not db.get(Level, data.level_id):
        raise HTTPException(422, "Niveau introuvable")
    if db.query(Group).filter_by(level_id=data.level_id, name=data.name.strip(), academic_year=data.academic_year.strip()).first():
        raise HTTPException(409, "Groupe déjà présent dans ce niveau et année")
    item = Group(level_id=data.level_id, name=data.name.strip()[:100], academic_year=data.academic_year.strip()[:20])
    db.add(item); db.flush(); event(db, "group_created", "success", item.name, actor_id=actor.id); db.commit()
    return {"id": item.id, "name": item.name}


@admin.patch("/groups/{group_id}")
async def update_group(group_id: int, data: GroupUpdate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Modifie un groupe."""
    item = db.get(Group, group_id)
    if not item:
        raise HTTPException(404, "Groupe introuvable")
    values = data.model_dump(exclude_unset=True)
    if values.get("status") not in (None, "active", "disabled"):
        raise HTTPException(422, "Statut de groupe invalide")
    for key, value in values.items():
        setattr(item, key, value)
    if values.get("status") == "disabled":
        await revoke_ineligible_group_sessions(db, item.id, actor.id, "group_policy_changed")
    event(db, "group_updated", "success", ",".join(values), actor_id=actor.id)
    db.commit()
    return {"id": item.id, "status": item.status}
