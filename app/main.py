"""Point d'entrée FastAPI assemblant l'architecture modulaire du projet."""
import asyncio
from contextlib import asynccontextmanager
import logging
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.sessions import SessionMiddleware

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import assign_role, hash_password
from app.models.user import User
from app.adapters import router
from app.services.session_service import expire_due_sessions
from app.services.retention_service import purge_old_events
from app.routers.auth import api as auth_api
from app.routers.access import api as access_api
from app.routers.health import api as health_api
from app.routers.users import admin as users_admin
from app.routers.academic import admin as academic_admin
from app.routers.courses import admin as courses_admin
from app.routers.timetable import admin as timetable_admin
from app.routers.exceptions import admin as exceptions_admin
from app.routers.sessions import admin as sessions_admin
from app.routers.events import admin as events_admin
from app.routers.dashboard import admin as dashboard_admin
from app.routers.radius import api as radius_api

ROOT = Path(__file__).resolve().parent
logger = logging.getLogger(__name__)


async def expire_access_sessions():
    while True:
        db = SessionLocal()
        try:
            await expire_due_sessions(db, router)
        except Exception as error:
            db.rollback()
            logger.error("session_expiry_worker_failed error_type=%s", type(error).__name__)
        finally:
            db.close()
        await asyncio.sleep(15)


async def audit_retention_worker():
    while True:
        if settings.access_event_retention_days > 0:
            db = SessionLocal()
            try:
                purge_old_events(db, settings.access_event_retention_days)
            except Exception as error:
                db.rollback()
                logger.error("audit_retention_worker_failed error_type=%s", type(error).__name__)
            finally:
                db.close()
        await asyncio.sleep(24 * 60 * 60)


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.app_env == "production" and settings.router_mode != "dry_run":
        raise RuntimeError("Le mode reseau reel reste verrouille jusqu'a validation en laboratoire")
    db = SessionLocal()
    try:
        bootstrap_admin = db.query(User).filter_by(matricule=settings.bootstrap_admin_matricule).first()
        if not bootstrap_admin and settings.bootstrap_admin_password:
            user = User(
                matricule=settings.bootstrap_admin_matricule,
                password_hash=hash_password(settings.bootstrap_admin_password.get_secret_value()),
                first_name="Administrateur",
                user_type="staff",
                status="active",
            )
            db.add(user)
            db.flush()
            assign_role(db, user, "admin")
            db.commit()
        elif not bootstrap_admin:
            logger.warning("bootstrap_admin_not_created reason=BOOTSTRAP_ADMIN_PASSWORD_missing")
    finally:
        db.close()
    expiry_task = asyncio.create_task(expire_access_sessions())
    retention_task = asyncio.create_task(audit_retention_worker())
    try:
        yield
    finally:
        expiry_task.cancel()
        retention_task.cancel()
        await asyncio.gather(expiry_task, retention_task, return_exceptions=True)


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)
app.add_middleware(SessionMiddleware, secret_key=settings.secret_key.get_secret_value(), session_cookie="access_session", max_age=8 * 60 * 60, same_site="strict", https_only=settings.app_env == "production")
for route_group in (auth_api, access_api, health_api, users_admin, academic_admin, courses_admin, timetable_admin, exceptions_admin, sessions_admin, events_admin, dashboard_admin, radius_api):
    app.include_router(route_group)
app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.middleware("http")
async def response_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Content-Security-Policy"] = "default-src 'self'; style-src 'self'; script-src 'self'; form-action 'self'; frame-ancestors 'none'"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/")
def portal():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/admin")
def admin_page():
    return FileResponse(ROOT / "static" / "admin.html")