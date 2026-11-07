"""
Modèles de données de l'application.

Ce package contient tous les modèles SQLAlchemy organisés par domaine.
"""
from app.models.user import User, Role, UserRole
from app.models.academic import Program, Level, Group
from app.models.course import Course, TimetableEntry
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
    "AccessException",
    "AccessSession",
    "AccessEvent",
]
