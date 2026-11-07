"""Make matricule uniqueness case-insensitive in the database."""
from alembic import op
import sqlalchemy as sa

revision = "0004_case_insensitive_matricule"
down_revision = "0003_user_session_version"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index("uq_users_matricule_lower", "users", [sa.text("lower(matricule)")], unique=True)


def downgrade():
    op.drop_index("uq_users_matricule_lower", table_name="users")
