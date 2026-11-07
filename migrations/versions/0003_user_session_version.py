"""Invalidate signed browser sessions after account or credential changes."""
from alembic import op
import sqlalchemy as sa

revision = "0003_user_session_version"
down_revision = "0002_access_exceptions"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("session_version", sa.Integer(), nullable=False, server_default="0"))


def downgrade():
    op.drop_column("users", "session_version")
