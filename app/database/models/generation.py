from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class GenerationTask(Base):
    __tablename__ = "generation_tasks"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    assistant_id: Mapped[int | None] = mapped_column(
        ForeignKey("writing_assistants.id"), index=True, nullable=True
    )
    writing_expert_id: Mapped[int | None] = mapped_column(
        ForeignKey("writing_experts.id"), index=True, nullable=True
    )
    content_type: Mapped[str] = mapped_column(String(32), nullable=False, default="copywriting")
    script_id: Mapped[int | None] = mapped_column(
        ForeignKey("scripts.id"), index=True, nullable=True
    )
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    user_instruction: Mapped[str | None] = mapped_column(Text, nullable=True)
    selected_expert_id: Mapped[str] = mapped_column(String(64), nullable=False)
    selected_expert_version: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="pending")
    trace: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    contents: Mapped[list["GeneratedContent"]] = relationship(
        back_populates="task", cascade="all, delete-orphan"
    )


class GeneratedContent(Base):
    __tablename__ = "generated_contents"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(
        ForeignKey("generation_tasks.id"), index=True, nullable=False
    )
    variant_index: Mapped[int] = mapped_column(nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    review_status: Mapped[str] = mapped_column(String(32), nullable=False)
    review_issues: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    task: Mapped[GenerationTask] = relationship(back_populates="contents")
    feedback: Mapped[list["ContentFeedback"]] = relationship(
        back_populates="content_item", cascade="all, delete-orphan"
    )


class ContentFeedback(Base):
    __tablename__ = "content_feedback"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    generated_content_id: Mapped[int] = mapped_column(
        ForeignKey("generated_contents.id"), index=True, nullable=False
    )
    rating: Mapped[str] = mapped_column(String(16), nullable=False)
    reason_tags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    edited_content: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    content_item: Mapped[GeneratedContent] = relationship(back_populates="feedback")


class StyleSignal(Base):
    __tablename__ = "style_signals"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    assistant_id: Mapped[int | None] = mapped_column(
        ForeignKey("writing_assistants.id"), index=True, nullable=True
    )
    writing_expert_id: Mapped[int | None] = mapped_column(
        ForeignKey("writing_experts.id"), index=True, nullable=True
    )
    generated_content_id: Mapped[int] = mapped_column(
        ForeignKey("generated_contents.id"), index=True, nullable=False
    )
    expert_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    expert_version: Mapped[str] = mapped_column(String(32), nullable=False)
    rating: Mapped[str] = mapped_column(String(16), nullable=False)
    signal_type: Mapped[str] = mapped_column(String(16), nullable=False)
    reason_tags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    weight: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class GenerationSource(Base):
    __tablename__ = "generation_sources"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    task_id: Mapped[int] = mapped_column(
        ForeignKey("generation_tasks.id"), index=True, nullable=False
    )
    source_type: Mapped[str] = mapped_column(String(64), nullable=False)
    source_id: Mapped[int] = mapped_column(nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    confidence: Mapped[float | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
