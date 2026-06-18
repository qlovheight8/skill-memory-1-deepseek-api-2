"""Add case training calibration metadata.

Revision ID: 0010
Revises: 0009
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0010"
down_revision: str | Sequence[str] | None = "0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("writing_cases") as batch_op:
        batch_op.add_column(
            sa.Column("learning_focus", sa.JSON(), nullable=True)
        )
        batch_op.add_column(sa.Column("review_note", sa.Text(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "rights_status",
                sa.String(length=32),
                server_default="unknown",
                nullable=False,
            )
        )
    op.execute(
        sa.text("UPDATE writing_cases SET learning_focus = '[]' WHERE learning_focus IS NULL")
    )
    with op.batch_alter_table("writing_cases") as batch_op:
        batch_op.alter_column(
            "learning_focus",
            existing_type=sa.JSON(),
            nullable=False,
        )


def downgrade() -> None:
    with op.batch_alter_table("writing_cases") as batch_op:
        batch_op.drop_column("rights_status")
        batch_op.drop_column("review_note")
        batch_op.drop_column("learning_focus")
