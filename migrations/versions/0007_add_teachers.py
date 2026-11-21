"""Add teachers table and teacher_id to courses."""
from alembic import op
import sqlalchemy as sa

revision = "0007_add_teachers"
down_revision = "0006_radius_accounting"
branch_labels = None
depends_on = None


def upgrade():
    # Créer la table teachers
    op.create_table("teachers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("matricule", sa.String(80), nullable=False, unique=True),
        sa.Column("first_name", sa.String(100), nullable=False),
        sa.Column("last_name", sa.String(100), nullable=False),
        sa.Column("email", sa.String(160), nullable=False, unique=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    # Index sur status pour les performances
    op.create_index("ix_teachers_status", "teachers", ["status"])
    # Ajouter teacher_id nullable dans courses
    op.add_column("courses", sa.Column("teacher_id", sa.Integer(), sa.ForeignKey("teachers.id", ondelete="RESTRICT"), nullable=True))
    # Index pour les performances
    op.create_index("ix_courses_teacher_id", "courses", ["teacher_id"])


def downgrade():
    op.drop_index("ix_courses_teacher_id", table_name="courses")
    op.drop_column("courses", "teacher_id")
    op.drop_index("ix_teachers_status", table_name="teachers")
    op.drop_table("teachers")
