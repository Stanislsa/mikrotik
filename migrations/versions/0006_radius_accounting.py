"""Add RADIUS accounting state and idempotency keys."""
from alembic import op
import sqlalchemy as sa

revision = "0006_radius_accounting"
down_revision = "0005_network_session_tracking"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("access_sessions", sa.Column("nas_ip_address", sa.String(length=45), nullable=True))
    op.add_column("access_sessions", sa.Column("input_octets", sa.BigInteger(), server_default="0", nullable=False))
    op.add_column("access_sessions", sa.Column("output_octets", sa.BigInteger(), server_default="0", nullable=False))
    op.add_column("access_sessions", sa.Column("accounting_session_time", sa.Integer(), nullable=True))
    op.add_column("access_sessions", sa.Column("last_accounting_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("access_sessions", sa.Column("acct_terminate_cause", sa.String(length=80), nullable=True))
    op.create_index("uq_access_sessions_nas_network_session", "access_sessions", ["nas_identifier", "network_session_id"], unique=True)
    op.create_index("uq_access_events_correlation_id", "access_events", ["correlation_id"], unique=True, postgresql_where=sa.text("correlation_id <> ''"), sqlite_where=sa.text("correlation_id <> ''"))


def downgrade():
    op.drop_index("uq_access_events_correlation_id", table_name="access_events")
    op.drop_index("uq_access_sessions_nas_network_session", table_name="access_sessions")
    op.drop_column("access_sessions", "acct_terminate_cause")
    op.drop_column("access_sessions", "last_accounting_at")
    op.drop_column("access_sessions", "accounting_session_time")
    op.drop_column("access_sessions", "output_octets")
    op.drop_column("access_sessions", "input_octets")
    op.drop_column("access_sessions", "nas_ip_address")
