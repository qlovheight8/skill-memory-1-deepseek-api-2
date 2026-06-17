"""Add cleanup audit logs.

Revision ID: 0009
Revises: 0008
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0009"
down_revision: str | Sequence[str] | None = "0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "cleanup_audit_logs",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("resource_type", sa.String(length=64), nullable=False),
        sa.Column("resource_id", sa.Integer(), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_cleanup_audit_logs_resource_type"),
        "cleanup_audit_logs",
        ["resource_type"],
    )
    op.create_index(
        op.f("ix_cleanup_audit_logs_resource_id"),
        "cleanup_audit_logs",
        ["resource_id"],
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_cleanup_audit_logs_resource_id"), table_name="cleanup_audit_logs")
    op.drop_index(op.f("ix_cleanup_audit_logs_resource_type"), table_name="cleanup_audit_logs")
    op.drop_table("cleanup_audit_logs")
