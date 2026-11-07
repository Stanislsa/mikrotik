"""
Routeur pour les health checks.
"""
from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy import text
from app.core.database import engine
from app.routers.common import admin_only
from app.models.user import User

api = APIRouter(prefix="/api")


@api.get("/health")
def health():
    """Health check de l'application."""
    return {"status": "ok", "service": "application"}


@api.get("/health/db")
def health_db():
    """Health check de la base de données."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        return {"status": "ok", "service": "database"}
    except Exception:
        return JSONResponse({"status": "unavailable", "service": "database"}, status_code=503)


@api.get("/health/router")
async def health_router(_admin: User = Depends(admin_only)):
    """Health check du routeur (admin uniquement)."""
    from app.adapters import safe_health
    from app.adapters.router_adapter import router as network_router
    return await safe_health(network_router)
