"""Create fictitious demo records. Requires a development DATABASE_URL and DEMO_STUDENT_PASSWORD."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings
from app.database import SessionLocal
from app.models import Course, Group, Level, Program, TimetableEntry, User
from app.security import assign_role, hash_password


def main():
    if settings.app_env != "development":
        raise SystemExit("Le jeu de démonstration est réservé à APP_ENV=development.")
    password = os.getenv("DEMO_STUDENT_PASSWORD", "")
    if len(password) < 12:
        raise SystemExit("Définissez DEMO_STUDENT_PASSWORD (12 caractères minimum) dans l’environnement.")
    db = SessionLocal()
    try:
        program = db.query(Program).filter_by(code="DEMO-SCI").first()
        if program is None:
            program = Program(code="DEMO-SCI", name="Formation fictive — Sciences")
            db.add(program); db.flush()
        level = db.query(Level).filter_by(program_id=program.id, name="DEMO-L1").first()
        if level is None:
            level = Level(program_id=program.id, name="DEMO-L1")
            db.add(level); db.flush()
        group = db.query(Group).filter_by(level_id=level.id, name="DEMO-A", academic_year="2026-2027").first()
        if group is None:
            group = Group(level_id=level.id, name="DEMO-A", academic_year="2026-2027")
            db.add(group); db.flush()
        course = db.query(Course).filter_by(code="DEMO-INF101").first()
        if course is None:
            course = Course(code="DEMO-INF101", name="Cours fictif — Informatique", session_type="course")
            db.add(course); db.flush()
        for weekday in range(7):
            if db.query(TimetableEntry).filter_by(group_id=group.id, course_id=course.id, weekday=weekday, status="active").first() is None:
                db.add(TimetableEntry(group_id=group.id, course_id=course.id, weekday=weekday, start_time="00:00", end_time="23:59", timezone_name=settings.app_timezone, status="active"))
        student = db.query(User).filter_by(matricule="DEMO-001").first()
        if student is None:
            student = User(matricule="DEMO-001", password_hash=hash_password(password), first_name="Étudiant", last_name="Démo", user_type="student", status="active", group_id=group.id)
            db.add(student); db.flush(); assign_role(db, student, "user")
        print("Données fictives créées ou déjà présentes: DEMO-SCI / DEMO-L1 / DEMO-A / DEMO-INF101 / DEMO-001; planning simulé tous les jours.")
    finally:
        db.commit()
        db.close()


if __name__ == "__main__":
    main()
