# Imports pour les modèles académiques
from datetime import datetime, timezone
from sqlalchemy import DateTime, ForeignKey, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.core.database import Base
from app.models.user import now_utc


class Program(Base):
    """
    Programme d'études (ex: Licence Informatique, Master Génie Civil).
    Structure hiérarchique: Program -> Level -> Group -> User
    """
    __tablename__ = "programs"
    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(160))
    status: Mapped[str] = mapped_column(String(20), default="active")
    levels: Mapped[list["Level"]] = relationship(back_populates="program")


class Level(Base):
    """
    Niveau dans un programme (ex: L1, L2, L3, M1, M2).
    Un niveau appartient à un programme et contient plusieurs groupes.
    """
    __tablename__ = "levels"
    id: Mapped[int] = mapped_column(primary_key=True)
    program_id: Mapped[int] = mapped_column(ForeignKey("programs.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(20), default="active")
    program: Mapped[Program] = relationship(back_populates="levels")
    groups: Mapped[list["Group"]] = relationship(back_populates="level")
    __table_args__ = (UniqueConstraint("program_id", "name"),)


class Group(Base):
    """
    Groupe d'étudiants (ex: Groupe A, Groupe B) dans un niveau et année académique.
    Les créneaux horaires sont définis par groupe.
    """
    __tablename__ = "groups"
    id: Mapped[int] = mapped_column(primary_key=True)
    level_id: Mapped[int] = mapped_column(ForeignKey("levels.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    academic_year: Mapped[str] = mapped_column(String(20), default="")
    status: Mapped[str] = mapped_column(String(20), default="active")
    level: Mapped[Level] = relationship(back_populates="groups")
    users: Mapped[list["User"]] = relationship(back_populates="group")
    __table_args__ = (UniqueConstraint("level_id", "name", "academic_year"),)
