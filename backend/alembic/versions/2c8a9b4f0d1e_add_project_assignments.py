"""add_project_assignments

Revision ID: 2c8a9b4f0d1e
Revises: 09b1b1d5926a
Create Date: 2026-05-11 14:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "2c8a9b4f0d1e"
down_revision: Union[str, Sequence[str], None] = "09b1b1d5926a"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "project_assignments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("project_id", sa.Integer(), nullable=False),
        sa.Column("annotator_id", sa.Integer(), nullable=False),
        sa.Column("assigned_by", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(["annotator_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["assigned_by"], ["users.id"]),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("project_id", "annotator_id", name="uq_project_assignment_project_annotator"),
    )
    op.create_index("ix_project_assignments_project_id", "project_assignments", ["project_id"])
    op.create_index("ix_project_assignments_annotator_id", "project_assignments", ["annotator_id"])
    op.create_index("ix_project_assignments_assigned_by", "project_assignments", ["assigned_by"])
    op.create_index(
        "idx_project_assignments_annotator_project",
        "project_assignments",
        ["annotator_id", "project_id"],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("idx_project_assignments_annotator_project", table_name="project_assignments")
    op.drop_index("ix_project_assignments_assigned_by", table_name="project_assignments")
    op.drop_index("ix_project_assignments_annotator_id", table_name="project_assignments")
    op.drop_index("ix_project_assignments_project_id", table_name="project_assignments")
    op.drop_table("project_assignments")
