"""add milestone and issue planning

Revision ID: c91f4a82b7e0
Revises: e8f1c3a94b27
Create Date: 2026-09-15 12:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "c91f4a82b7e0"
down_revision: Union[str, Sequence[str], None] = "e8f1c3a94b27"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "milestone",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    with op.batch_alter_table("issue", schema=None) as batch_op:
        batch_op.add_column(sa.Column("due_date", sa.Date(), nullable=True))
        batch_op.add_column(sa.Column("milestone_id", sa.Integer(), nullable=True))
        batch_op.create_index(
            "ix_issue_milestone_id", ["milestone_id"], unique=False
        )
        batch_op.create_foreign_key(
            "fk_issue_milestone_id",
            "milestone",
            ["milestone_id"],
            ["id"],
        )


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("issue", schema=None) as batch_op:
        batch_op.drop_constraint("fk_issue_milestone_id", type_="foreignkey")
        batch_op.drop_index("ix_issue_milestone_id")
        batch_op.drop_column("milestone_id")
        batch_op.drop_column("due_date")
    op.drop_table("milestone")
