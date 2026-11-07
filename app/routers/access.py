"""
Routeur pour les décisions d'accès.
"""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.routers.common import current_user
from app.models.user import User
from app.services.decision_service import evaluate_access

api = APIRouter(prefix="/api")


@api.get("/access/decision")
def access_decision(user: User = Depends(current_user), db: Session = Depends(get_db)):
    """Obtient la décision d'accès pour l'utilisateur courant."""
    return evaluate_access(db, user)
