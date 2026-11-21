"""
Schémas Pydantic pour la validation des données API.

Ce package contient tous les schémas organisés par domaine.
"""
from app.schemas.user import LoginInput, UserCreate, UserUpdate, UserView
from app.schemas.academic import GroupCreate, GroupUpdate, ProgramUpdate, LevelUpdate
from app.schemas.course import CourseCreate, CourseUpdate, TimetableCreate, TimetableUpdate
from app.schemas.access import AccessExceptionCreate, AccessExceptionUpdate
from app.schemas.event import EventView
from app.schemas.room import RoomCreate, RoomUpdate, RoomView

__all__ = [
    "LoginInput",
    "UserCreate",
    "UserUpdate",
    "UserView",
    "GroupCreate",
    "GroupUpdate",
    "ProgramUpdate",
    "LevelUpdate",
    "CourseCreate",
    "CourseUpdate",
    "TimetableCreate",
    "TimetableUpdate",
    "AccessExceptionCreate",
    "AccessExceptionUpdate",
    "EventView",
    "RoomCreate",
    "RoomUpdate",
    "RoomView",
]
