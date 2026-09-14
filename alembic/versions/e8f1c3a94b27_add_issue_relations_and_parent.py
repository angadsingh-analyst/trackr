"""add issue relations and parent

Revision ID: e8f1c3a94b27
Revises: d4b8c1e27a90
Create Date: 2026-09-15 00:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "e8f1c3a94b27"
down_revision: Union[str, Sequence[str], None] = "d4b8c1e27a90"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("issue", schema=None) as batch_op:
        batch_op.add_column(sa.Column("parent_issue_id", sa.Integer(), nullable=True))
        batch_op.create_index(
            "ix_issue_parent_issue_id", ["parent_issue_id"], unique=False
        )
        batch_op.create_foreign_key(
            "fk_issue_parent_issue_id",
            "issue",
            ["parent_issue_id"],
            ["id"],
        )
        batch_op.create_check_constraint(
            "ck_issue_no_self_parent",
            "parent_issue_id IS NULL OR parent_issue_id != id",
        )

    op.create_table(
        "issuerelation",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("source_issue_id", sa.Integer(), nullable=False),
        sa.Column("target_issue_id", sa.Integer(), nullable=False),
        sa.Column("relation_type", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.CheckConstraint(
            "source_issue_id != target_issue_id",
            name="ck_issuerelation_no_self",
        ),
        sa.ForeignKeyConstraint(["source_issue_id"], ["issue.id"]),
        sa.ForeignKeyConstraint(["target_issue_id"], ["issue.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "source_issue_id",
            "target_issue_id",
            "relation_type",
            name="uq_issuerelation_endpoints_type",
        ),
    )
    op.create_index(
        "ix_issuerelation_target_issue_id",
        "issuerelation",
        ["target_issue_id"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_issuerelation_target_issue_id", table_name="issuerelation")
    op.drop_table("issuerelation")
    with op.batch_alter_table("issue", schema=None) as batch_op:
        batch_op.drop_constraint("ck_issue_no_self_parent", type_="check")
        batch_op.drop_constraint("fk_issue_parent_issue_id", type_="foreignkey")
        batch_op.drop_index("ix_issue_parent_issue_id")
        batch_op.drop_column("parent_issue_id")
