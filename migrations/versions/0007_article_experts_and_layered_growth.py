"""Add article experts and layered growth.

Revision ID: 0007
Revises: 0006
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0007"
down_revision: str | Sequence[str] | None = "0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "writing_experts",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("assistant_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("expert_type", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("style_profile", sa.Text(), nullable=True),
        sa.Column("structure_rules", sa.JSON(), nullable=False),
        sa.Column("forbidden_rules", sa.JSON(), nullable=False),
        sa.Column("default_prompt", sa.Text(), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["assistant_id"], ["writing_assistants.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("assistant_id", "name", name="uq_writing_experts_assistant_name"),
    )
    op.create_index(op.f("ix_writing_experts_assistant_id"), "writing_experts", ["assistant_id"])
    op.create_index(op.f("ix_writing_experts_expert_type"), "writing_experts", ["expert_type"])

    with op.batch_alter_table("writing_cases") as batch_op:
        batch_op.add_column(sa.Column("expert_id", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "memory_scope",
                sa.String(length=32),
                server_default="assistant",
                nullable=False,
            )
        )
        batch_op.create_index(op.f("ix_writing_cases_expert_id"), ["expert_id"])
        batch_op.create_foreign_key(
            "fk_writing_cases_expert_id_writing_experts",
            "writing_experts",
            ["expert_id"],
            ["id"],
        )

    with op.batch_alter_table("memory_items") as batch_op:
        batch_op.add_column(sa.Column("expert_id", sa.Integer(), nullable=True))
        batch_op.create_index(op.f("ix_memory_items_expert_id"), ["expert_id"])
        batch_op.create_foreign_key(
            "fk_memory_items_expert_id_writing_experts",
            "writing_experts",
            ["expert_id"],
            ["id"],
        )

    with op.batch_alter_table("generation_tasks") as batch_op:
        batch_op.add_column(sa.Column("writing_expert_id", sa.Integer(), nullable=True))
        batch_op.add_column(
            sa.Column(
                "content_type",
                sa.String(length=32),
                server_default="copywriting",
                nullable=False,
            )
        )
        batch_op.alter_column("script_id", existing_type=sa.Integer(), nullable=True)
        batch_op.create_index(op.f("ix_generation_tasks_writing_expert_id"), ["writing_expert_id"])
        batch_op.create_foreign_key(
            "fk_generation_tasks_writing_expert_id_writing_experts",
            "writing_experts",
            ["writing_expert_id"],
            ["id"],
        )

    with op.batch_alter_table("style_signals") as batch_op:
        batch_op.add_column(sa.Column("writing_expert_id", sa.Integer(), nullable=True))
        batch_op.create_index(op.f("ix_style_signals_writing_expert_id"), ["writing_expert_id"])
        batch_op.create_foreign_key(
            "fk_style_signals_writing_expert_id_writing_experts",
            "writing_experts",
            ["writing_expert_id"],
            ["id"],
        )


def downgrade() -> None:
    with op.batch_alter_table("style_signals") as batch_op:
        batch_op.drop_constraint(
            "fk_style_signals_writing_expert_id_writing_experts",
            type_="foreignkey",
        )
        batch_op.drop_index(op.f("ix_style_signals_writing_expert_id"))
        batch_op.drop_column("writing_expert_id")

    with op.batch_alter_table("generation_tasks") as batch_op:
        batch_op.drop_constraint(
            "fk_generation_tasks_writing_expert_id_writing_experts",
            type_="foreignkey",
        )
        batch_op.drop_index(op.f("ix_generation_tasks_writing_expert_id"))
        batch_op.alter_column("script_id", existing_type=sa.Integer(), nullable=False)
        batch_op.drop_column("content_type")
        batch_op.drop_column("writing_expert_id")

    with op.batch_alter_table("memory_items") as batch_op:
        batch_op.drop_constraint(
            "fk_memory_items_expert_id_writing_experts",
            type_="foreignkey",
        )
        batch_op.drop_index(op.f("ix_memory_items_expert_id"))
        batch_op.drop_column("expert_id")

    with op.batch_alter_table("writing_cases") as batch_op:
        batch_op.drop_constraint(
            "fk_writing_cases_expert_id_writing_experts",
            type_="foreignkey",
        )
        batch_op.drop_index(op.f("ix_writing_cases_expert_id"))
        batch_op.drop_column("memory_scope")
        batch_op.drop_column("expert_id")

    op.drop_index(op.f("ix_writing_experts_expert_type"), table_name="writing_experts")
    op.drop_index(op.f("ix_writing_experts_assistant_id"), table_name="writing_experts")
    op.drop_table("writing_experts")
