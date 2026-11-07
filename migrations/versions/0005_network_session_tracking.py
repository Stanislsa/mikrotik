"""Track RADIUS/NAS session identity and closure reason."""
from alembic import op
import sqlalchemy as sa

revision = "0005_network_session_tracking"
down_revision = "0004_case_insensitive_matricule"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("access_sessions", sa.Column("network_session_id", sa.String(length=160), nullable=True))
    op.add_column("access_sessions", sa.Column("nas_identifier", sa.String(length=160), nullable=True))
    op.add_column("access_sessions", sa.Column("close_reason", sa.String(length=200), nullable=False, server_default=""))
    op.create_index("ix_access_sessions_network_session_id", "access_sessions", ["network_session_id"])


def downgrade():
    op.drop_index("ix_access_sessions_network_session_id", table_name="access_sessions")
    op.drop_column("access_sessions", "close_reason")
    op.drop_column("access_sessions", "nas_identifier")
    op.drop_column("access_sessions", "network_session_id")
