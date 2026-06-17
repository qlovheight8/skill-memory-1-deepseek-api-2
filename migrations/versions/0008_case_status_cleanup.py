"""Add case status for cleanup workflows.

Revision ID: 0008
Revises: 0007
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0008"
down_revision: str | Sequence[str] | None = "0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("writing_cases") as batch_op:
        batch_op.add_column(
            sa.Column(
                "status",
                sa.String(length=32),
                server_default="active",
                nullable=False,
            )
        )


def downgrade() -> None:
    with op.batch_alter_table("writing_cases") as batch_op:
        batch_op.drop_column("status")
