"""
Routeur pour la gestion des salles.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.user import User
from app.models.room import Room
from app.schemas.room import RoomCreate, RoomUpdate, RoomView
from app.routers.common import event, admin_only

admin = APIRouter(prefix="/api/admin/rooms", tags=["rooms"])


@admin.post("", status_code=201)
def create_room(data: RoomCreate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Crée une nouvelle salle."""
    if db.query(Room).filter_by(code=data.code).first():
        raise HTTPException(409, "Code de salle déjà utilisé")
    item = Room(code=data.code, name=data.name, capacity=data.capacity)
    db.add(item)
    db.flush()
    event(db, "room_created", "success", data.code, actor_id=actor.id)
    db.commit()
    return {"id": item.id, "code": item.code, "name": item.name}


@admin.get("")
def list_rooms(skip: int = 0, limit: int = 100, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Liste toutes les salles avec pagination."""
    query = db.query(Room).order_by(Room.code)
    total = query.count()
    items = query.offset(skip).limit(limit).all()
    return {
        "total": total,
        "skip": skip,
        "limit": limit,
        "items": [RoomView.model_validate(item) for item in items],
    }


@admin.patch("/{room_id}")
def update_room(room_id: int, data: RoomUpdate, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Modifie une salle."""
    item = db.get(Room, room_id)
    if not item:
        raise HTTPException(404, "Salle introuvable")
    values = data.model_dump(exclude_unset=True)
    if values.get("status") not in (None, "active", "disabled"):
        raise HTTPException(422, "Statut de salle invalide")
    for key, value in values.items():
        setattr(item, key, value)
    event(db, "room_updated", "success", ",".join(values), actor_id=actor.id)
    db.commit()
    return {"id": item.id, "status": item.status}


@admin.delete("/{room_id}")
def delete_room(room_id: int, actor: User = Depends(admin_only), db: Session = Depends(get_db)):
    """Supprime une salle."""
    item = db.get(Room, room_id)
    if not item:
        raise HTTPException(404, "Salle introuvable")
    try:
        db.delete(item)
        db.flush()
        event(db, "room_deleted", "success", item.code, actor_id=actor.id)
        db.commit()
        return {"id": item.id}
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Impossible de supprimer : la salle est référencée par des créneaux horaires")
