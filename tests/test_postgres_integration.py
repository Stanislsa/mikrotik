import os

import pytest
from sqlalchemy.exc import IntegrityError

from app.models import User

pytestmark = pytest.mark.skipif(
    not os.environ.get("TEST_DATABASE_URL", "").startswith("postgresql"),
    reason="Requires an isolated PostgreSQL test database",
)

def test_matricule_uniqueness_is_case_insensitive_on_postgresql(db_session):
    db_session.add(User(matricule="PG-Case-Unique", password_hash="unused"))
    db_session.flush()

    db_session.add(User(matricule="pg-case-unique", password_hash="unused"))
    with pytest.raises(IntegrityError):
        db_session.flush()
