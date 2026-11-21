"""Add rooms table and room_id to timetable_entries."""
from alembic import op
import sqlalchemy as sa

revision = "0008_add_rooms"
down_revision = "0007_add_teachers"
branch_labels = None
depends_on = None


def upgrade():
    # Créer la table rooms
    op.create_table("rooms",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(40), nullable=False, unique=True),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("capacity", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    # Index sur status pour les performances
    op.create_index("ix_rooms_status", "rooms", ["status"])
    # Ajouter room_id nullable dans timetable_entries
    op.add_column("timetable_entries", sa.Column("room_id", sa.Integer(), sa.ForeignKey("rooms.id", ondelete="RESTRICT"), nullable=True))
    # Index pour les performances
    op.create_index("ix_timetable_entries_room_id", "timetable_entries", ["room_id"])


def downgrade():
    op.drop_index("ix_timetable_entries_room_id", table_name="timetable_entries")
    op.drop_column("timetable_entries", "room_id")
    op.drop_index("ix_rooms_status", table_name="rooms")
    op.drop_table("rooms")
