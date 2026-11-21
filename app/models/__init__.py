"""
Modèles de données de l'application.

Ce package contient tous les modèles SQLAlchemy organisés par domaine.
"""
from app.models.user import User, Role, UserRole
from app.models.academic import Program, Level, Group
from app.models.course import Course, TimetableEntry
from app.models.teacher import Teacher
from app.models.room import Room
from app.models.access import AccessException, AccessSession, AccessEvent

__all__ = [
    "User",
    "Role",
    "UserRole",
    "Program",
    "Level",
    "Group",
    "Course",
    "TimetableEntry",
    "Teacher",
    "Room",
    "AccessException",
    "AccessSession",
    "AccessEvent",
]
