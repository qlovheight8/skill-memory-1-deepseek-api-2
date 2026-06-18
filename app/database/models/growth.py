from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base


class WritingCase(Base):
    __tablename__ = "writing_cases"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    assistant_id: Mapped[int | None] = mapped_column(
        ForeignKey("writing_assistants.id"), index=True, nullable=True
    )
    expert_id: Mapped[int | None] = mapped_column(
        ForeignKey("writing_experts.id"), index=True, nullable=True
    )
    memory_scope: Mapped[str] = mapped_column(String(32), nullable=False, default="assistant")
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    platform: Mapped[str] = mapped_column(String(32), nullable=False, default="douyin")
    script_tags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, default="manual")
    source_url: Mapped[str | None] = mapped_column(String(1024), nullable=True)
    quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    learning_focus: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    review_note: Mapped[str | None] = mapped_column(Text, nullable=True)
    rights_status: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    insights: Mapped[list["CaseInsight"]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )


class CaseInsight(Base):
    __tablename__ = "case_insights"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    case_id: Mapped[int] = mapped_column(ForeignKey("writing_cases.id"), index=True, nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    techniques: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    tone_tags: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    structure: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    risks: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    case: Mapped[WritingCase] = relationship(back_populates="insights")


class MemoryItem(Base):
    __tablename__ = "memory_items"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    assistant_id: Mapped[int | None] = mapped_column(
        ForeignKey("writing_assistants.id"), index=True, nullable=True
    )
    expert_id: Mapped[int | None] = mapped_column(
        ForeignKey("writing_experts.id"), index=True, nullable=True
    )
    memory_type: Mapped[str] = mapped_column(String(64), nullable=False)
    scope: Mapped[str] = mapped_column(String(64), nullable=False, default="store")
    content: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="candidate")
    confidence: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    evidence_count: Mapped[int] = mapped_column(nullable=False, default=0)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
    evidences: Mapped[list["MemoryEvidence"]] = relationship(
        back_populates="memory", cascade="all, delete-orphan"
    )


class MemoryEvidence(Base):
    __tablename__ = "memory_evidences"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    memory_id: Mapped[int] = mapped_column(
        ForeignKey("memory_items.id"), index=True, nullable=False
    )
    evidence_type: Mapped[str] = mapped_column(String(64), nullable=False)
    evidence_id: Mapped[int] = mapped_column(nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    memory: Mapped[MemoryItem] = relationship(back_populates="evidences")


class MemoryEvent(Base):
    __tablename__ = "memory_events"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    memory_id: Mapped[int] = mapped_column(
        ForeignKey("memory_items.id"), index=True, nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    to_status: Mapped[str] = mapped_column(String(32), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
