"""add issue archived_at

Revision ID: f3a9c6d21e84
Revises: c27ef0ad7301
Create Date: 2026-09-14 12:40:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = "f3a9c6d21e84"
down_revision: Union[str, Sequence[str], None] = "c27ef0ad7301"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    with op.batch_alter_table("issue", schema=None) as batch_op:
        batch_op.add_column(sa.Column("archived_at", sa.DateTime(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table("issue", schema=None) as batch_op:
        batch_op.drop_column("archived_at")
