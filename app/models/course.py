# Imports pour les modèles de cours et emploi du temps
from datetime import date, datetime, timezone
from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.user import now_utc


class Course(Base):
    """
    Catalogue des cours/UE (ex: INF101, MAT202).
    Utilisé dans l'emploi du temps pour identifier le cours d'un créneau.
    """
    __tablename__ = "courses"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(160))
    session_type: Mapped[str] = mapped_column(String(20), default="course")
    status: Mapped[str] = mapped_column(String(20), default="active")
    teacher_id: Mapped[int | None] = mapped_column(ForeignKey("teachers.id", ondelete="RESTRICT"), nullable=True, index=True)
    teacher: Mapped["Teacher"] = relationship()


class TimetableEntry(Base):
    """
    Créneau horaire dans l'emploi du temps.
    
    Deux types de planning:
    - Récurrent: weekday défini (0=lundi, 6=dimanche), specific_date=NULL
    - Ponctuel: specific_date défini, weekday=NULL
    
    Heures au format HH:MM dans le fuseau horaire spécifié.
    Contraintes: pas de chevauchement, début < fin, valid_from <= valid_until.
    """
    __tablename__ = "timetable_entries"
    id: Mapped[int] = mapped_column(primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    group_id: Mapped[int] = mapped_column(ForeignKey("groups.id", ondelete="CASCADE"), index=True)
    room_id: Mapped[int | None] = mapped_column(ForeignKey("rooms.id", ondelete="RESTRICT"), nullable=True, index=True)
    weekday: Mapped[int | None] = mapped_column(Integer, nullable=True)  # Monday=0; null for one-off
    specific_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    start_time: Mapped[str] = mapped_column(String(5))
    end_time: Mapped[str] = mapped_column(String(5))
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)
    valid_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    timezone_name: Mapped[str] = mapped_column(String(64), default="Indian/Antananarivo")
    status: Mapped[str] = mapped_column(String(20), default="active", index=True)
    created_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now_utc, onupdate=now_utc)
    course: Mapped[Course] = relationship()
    group: Mapped["Group"] = relationship()
    room: Mapped["Room | None"] = relationship()
    __table_args__ = (
        CheckConstraint("weekday IS NULL OR weekday BETWEEN 0 AND 6", name="ck_timetable_weekday"),
        CheckConstraint("start_time < end_time", name="ck_timetable_time_order"),
        CheckConstraint("weekday IS NOT NULL OR specific_date IS NOT NULL", name="ck_timetable_recurring_or_once"),
        CheckConstraint("weekday IS NULL OR specific_date IS NULL", name="ck_timetable_exactly_one_schedule_kind"),
        CheckConstraint("valid_from IS NULL OR valid_until IS NULL OR valid_from <= valid_until", name="ck_timetable_valid_dates"),
    )
