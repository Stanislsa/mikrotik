"""
Schémas pour les cours et l'emploi du temps.
"""
from datetime import date, datetime
from pydantic import BaseModel, Field


class CourseCreate(BaseModel):
    """Données pour créer un cours."""
    code: str = Field(min_length=1, max_length=40)
    name: str = Field(min_length=1, max_length=160)
    session_type: str = "course"
    teacher_id: int | None = None


class CourseUpdate(BaseModel):
    """Données pour modifier un cours."""
    name: str | None = Field(default=None, min_length=1, max_length=160)
    session_type: str | None = None
    status: str | None = None
    teacher_id: int | None = None


class TimetableCreate(BaseModel):
    """
    Données pour créer un créneau horaire.
    
    Soit weekday (récurrent), soit specific_date (ponctuel), mais pas les deux.
    Heures au format HH:MM (24h).
    """
    course_id: int
    group_id: int
    room_id: int | None = None
    weekday: int | None = Field(default=None, ge=0, le=6)
    specific_date: date | None = None
    start_time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    end_time: str = Field(pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    valid_from: date | None = None
    valid_until: date | None = None
    timezone_name: str = "Indian/Antananarivo"


class TimetableUpdate(BaseModel):
    """Données pour modifier un créneau horaire."""
    course_id: int | None = None
    group_id: int | None = None
    status: str | None = None
    weekday: int | None = Field(default=None, ge=0, le=6)
    specific_date: date | None = None
    start_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    end_time: str | None = Field(default=None, pattern=r"^([01]\d|2[0-3]):[0-5]\d$")
    valid_from: date | None = None
    valid_until: date | None = None
    timezone_name: str | None = None
    room_id: int | None = None
