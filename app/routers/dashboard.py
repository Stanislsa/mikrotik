"""
Routeur pour le tableau de bord administrateur.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.models.access import AccessException, AccessSession
from app.models.user import User
from app.routers.common import current_user, administrator
from app.adapters import safe_health
from app.adapters.router_adapter import router as network_router

admin = APIRouter(prefix="/api/admin", tags=["dashboard"])


@admin.get("/dashboard")
async def dashboard(user: User = Depends(administrator), db: Session = Depends(get_db)):
    """Tableau de bord administrateur."""
    return {
        "users_active": db.query(User).filter_by(status="active").count(),
        "users_disabled": db.query(User).filter_by(status="disabled").count(),
        "sessions_active": db.query(AccessSession).filter_by(status="active").count(),
        "sessions_pending": db.query(AccessSession).filter_by(status="pending").count(),
        "exceptions_active": db.query(AccessException).filter_by(status="active").count(),
        "router": await safe_health(network_router),
    }
