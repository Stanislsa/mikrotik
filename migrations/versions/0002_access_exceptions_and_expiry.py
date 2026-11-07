"""Add bounded access exceptions and session expiration timestamps."""
from alembic import op
import sqlalchemy as sa

revision = "0002_access_exceptions"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("access_sessions", sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_access_sessions_expires_at", "access_sessions", ["expires_at"])
    op.create_table(
        "access_exceptions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=True),
        sa.Column("group_id", sa.Integer(), sa.ForeignKey("groups.id", ondelete="CASCADE"), nullable=True),
        sa.Column("action", sa.String(10), nullable=False),
        sa.Column("valid_from", sa.DateTime(timezone=True), nullable=False),
        sa.Column("valid_until", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reason", sa.String(200), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("created_by", sa.Integer(), sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("(user_id IS NULL) <> (group_id IS NULL)", name="ck_exception_one_scope"),
        sa.CheckConstraint("action IN ('allow', 'deny')", name="ck_exception_action"),
        sa.CheckConstraint("valid_from < valid_until", name="ck_exception_time_order"),
    )
    op.create_index("ix_access_exceptions_user_id", "access_exceptions", ["user_id"])
    op.create_index("ix_access_exceptions_group_id", "access_exceptions", ["group_id"])
    op.create_index("ix_access_exceptions_status", "access_exceptions", ["status"])


def downgrade():
    op.drop_table("access_exceptions")
    op.drop_index("ix_access_sessions_expires_at", table_name="access_sessions")
    op.drop_column("access_sessions", "expires_at")
