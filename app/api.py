"""Façade de compatibilité assemblant les routeurs fonctionnels modulaires."""
from fastapi import APIRouter
from app.routers.auth import api as auth_api
from app.routers.access import api as access_api
from app.routers.health import api as health_api
from app.routers.users import admin as users_admin
from app.routers.academic import admin as academic_admin
from app.routers.courses import admin as courses_admin
from app.routers.teachers import admin as teachers_admin
from app.routers.rooms import admin as rooms_admin
from app.routers.timetable import admin as timetable_admin
from app.routers.exceptions import admin as exceptions_admin
from app.routers.sessions import admin as sessions_admin
from app.routers.events import admin as events_admin
from app.routers.dashboard import admin as dashboard_admin

api = APIRouter()
admin = APIRouter()
for router in (auth_api, access_api, health_api):
    api.include_router(router)
for router in (users_admin, academic_admin, courses_admin, teachers_admin, rooms_admin, timetable_admin, exceptions_admin, sessions_admin, events_admin, dashboard_admin):
    admin.include_router(router)