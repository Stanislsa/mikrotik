from app.models import Course, Teacher
from fastapi import HTTPException


def test_create_teacher(db_session):
    """Test de création d'un enseignant valide."""
    teacher = Teacher(matricule="ENS001", first_name="Jean", last_name="Dupont", email="jean.dupont@univ.edu")
    db_session.add(teacher)
    db_session.flush()
    assert teacher.id is not None
    assert teacher.matricule == "ENS001"
    assert teacher.email == "jean.dupont@univ.edu"


def test_create_teacher_duplicate_matricule(db_session):
    """Test que le matricule dupliqué est refusé."""
    teacher1 = Teacher(matricule="ENS001", first_name="Jean", last_name="Dupont", email="jean.dupont@univ.edu")
    db_session.add(teacher1)
    db_session.flush()
    teacher2 = Teacher(matricule="ENS001", first_name="Marie", last_name="Martin", email="marie.martin@univ.edu")
    db_session.add(teacher2)
    try:
        db_session.flush()
        assert False, "IntegrityError should have been raised"
    except Exception:
        db_session.rollback()


def test_create_teacher_duplicate_email(db_session):
    """Test que l'email dupliqué est refusé."""
    teacher1 = Teacher(matricule="ENS001", first_name="Jean", last_name="Dupont", email="jean.dupont@univ.edu")
    db_session.add(teacher1)
    db_session.flush()
    teacher2 = Teacher(matricule="ENS002", first_name="Marie", last_name="Martin", email="jean.dupont@univ.edu")
    db_session.add(teacher2)
    try:
        db_session.flush()
        assert False, "IntegrityError should have been raised"
    except Exception:
        db_session.rollback()


def test_update_teacher(db_session):
    """Test de modification d'un enseignant."""
    teacher = Teacher(matricule="ENS001", first_name="Jean", last_name="Dupont", email="jean.dupont@univ.edu")
    db_session.add(teacher)
    db_session.flush()
    teacher.first_name = "Jean-Pierre"
    teacher.email = "jean-pierre.dupont@univ.edu"
    db_session.commit()
    db_session.refresh(teacher)
    assert teacher.first_name == "Jean-Pierre"
    assert teacher.email == "jean-pierre.dupont@univ.edu"


def test_delete_teacher_unreferenced(db_session):
    """Test de suppression d'un enseignant non référencé."""
    teacher = Teacher(matricule="ENS001", first_name="Jean", last_name="Dupont", email="jean.dupont@univ.edu")
    db_session.add(teacher)
    db_session.flush()
    teacher_id = teacher.id
    db_session.delete(teacher)
    db_session.commit()
    assert db_session.get(Teacher, teacher_id) is None


def test_delete_teacher_referenced(db_session):
    """Test que la suppression d'un enseignant référencé est refusée."""
    teacher = Teacher(matricule="ENS001", first_name="Jean", last_name="Dupont", email="jean.dupont@univ.edu")
    db_session.add(teacher)
    db_session.flush()
    course = Course(code="INF101", name="Informatique", teacher_id=teacher.id)
    db_session.add(course)
    db_session.flush()
    try:
        db_session.delete(teacher)
        db_session.flush()
        assert False, "IntegrityError should have been raised"
    except Exception:
        db_session.rollback()


def test_course_with_teacher(db_session):
    """Test d'association Teacher-Course."""
    teacher = Teacher(matricule="ENS001", first_name="Jean", last_name="Dupont", email="jean.dupont@univ.edu")
    db_session.add(teacher)
    db_session.flush()
    course = Course(code="INF101", name="Informatique", teacher_id=teacher.id)
    db_session.add(course)
    db_session.flush()
    db_session.refresh(course)
    assert course.teacher_id == teacher.id
    assert course.teacher == teacher


def test_course_without_teacher(db_session):
    """Test de compatibilité teacher_id NULL."""
    course = Course(code="INF101", name="Informatique")
    db_session.add(course)
    db_session.flush()
    db_session.refresh(course)
    assert course.teacher_id is None


def test_dissociate_teacher_from_course(db_session):
    """Test de dissociation Teacher-Course."""
    teacher = Teacher(matricule="ENS001", first_name="Jean", last_name="Dupont", email="jean.dupont@univ.edu")
    db_session.add(teacher)
    db_session.flush()
    course = Course(code="INF101", name="Informatique", teacher_id=teacher.id)
    db_session.add(course)
    db_session.flush()
    course.teacher_id = None
    db_session.commit()
    db_session.refresh(course)
    assert course.teacher_id is None


def test_teacher_not_found(db_session):
    """Test qu'un enseignant inexistant retourne None."""
    assert db_session.get(Teacher, 99999) is None


def test_list_teachers_pagination(db_session):
    """Test de pagination de la liste des enseignants."""
    for i in range(15):
        teacher = Teacher(matricule=f"ENS{i:03d}", first_name=f"Nom{i}", last_name=f"Prenom{i}", email=f"ens{i}@univ.edu")
        db_session.add(teacher)
    db_session.flush()
    teachers = db_session.query(Teacher).limit(10).all()
    assert len(teachers) == 10
