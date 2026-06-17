"""Add multi assistant spaces.

Revision ID: 0006
Revises: 0005
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "writing_assistants",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(length=128), nullable=False),
        sa.Column("platform", sa.String(length=64), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("default_word_count", sa.Integer(), nullable=False),
        sa.Column("style_profile", sa.Text(), nullable=True),
        sa.Column("target_audience", sa.Text(), nullable=True),
        sa.Column("forbidden_rules", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_index(op.f("ix_writing_assistants_name"), "writing_assistants", ["name"])
    op.create_index(op.f("ix_writing_assistants_platform"), "writing_assistants", ["platform"])

    with op.batch_alter_table("writing_cases") as batch_op:
        batch_op.add_column(sa.Column("assistant_id", sa.Integer(), nullable=True))
        batch_op.create_index(op.f("ix_writing_cases_assistant_id"), ["assistant_id"])
        batch_op.create_foreign_key(
            "fk_writing_cases_assistant_id_writing_assistants",
            "writing_assistants",
            ["assistant_id"],
            ["id"],
        )

    with op.batch_alter_table("memory_items") as batch_op:
        batch_op.add_column(sa.Column("assistant_id", sa.Integer(), nullable=True))
        batch_op.create_index(op.f("ix_memory_items_assistant_id"), ["assistant_id"])
        batch_op.create_foreign_key(
            "fk_memory_items_assistant_id_writing_assistants",
            "writing_assistants",
            ["assistant_id"],
            ["id"],
        )

    with op.batch_alter_table("generation_tasks") as batch_op:
        batch_op.add_column(sa.Column("assistant_id", sa.Integer(), nullable=True))
        batch_op.create_index(op.f("ix_generation_tasks_assistant_id"), ["assistant_id"])
        batch_op.create_foreign_key(
            "fk_generation_tasks_assistant_id_writing_assistants",
            "writing_assistants",
            ["assistant_id"],
            ["id"],
        )

    with op.batch_alter_table("style_signals") as batch_op:
        batch_op.add_column(sa.Column("assistant_id", sa.Integer(), nullable=True))
        batch_op.create_index(op.f("ix_style_signals_assistant_id"), ["assistant_id"])
        batch_op.create_foreign_key(
            "fk_style_signals_assistant_id_writing_assistants",
            "writing_assistants",
            ["assistant_id"],
            ["id"],
        )


def downgrade() -> None:
    with op.batch_alter_table("style_signals") as batch_op:
        batch_op.drop_constraint(
            "fk_style_signals_assistant_id_writing_assistants",
            type_="foreignkey",
        )
        batch_op.drop_index(op.f("ix_style_signals_assistant_id"))
        batch_op.drop_column("assistant_id")

    with op.batch_alter_table("generation_tasks") as batch_op:
        batch_op.drop_constraint(
            "fk_generation_tasks_assistant_id_writing_assistants",
            type_="foreignkey",
        )
        batch_op.drop_index(op.f("ix_generation_tasks_assistant_id"))
        batch_op.drop_column("assistant_id")

    with op.batch_alter_table("memory_items") as batch_op:
        batch_op.drop_constraint(
            "fk_memory_items_assistant_id_writing_assistants",
            type_="foreignkey",
        )
        batch_op.drop_index(op.f("ix_memory_items_assistant_id"))
        batch_op.drop_column("assistant_id")

    with op.batch_alter_table("writing_cases") as batch_op:
        batch_op.drop_constraint(
            "fk_writing_cases_assistant_id_writing_assistants",
            type_="foreignkey",
        )
        batch_op.drop_index(op.f("ix_writing_cases_assistant_id"))
        batch_op.drop_column("assistant_id")

    op.drop_index(op.f("ix_writing_assistants_platform"), table_name="writing_assistants")
    op.drop_index(op.f("ix_writing_assistants_name"), table_name="writing_assistants")
    op.drop_table("writing_assistants")
