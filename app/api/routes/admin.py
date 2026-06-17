from collections import Counter
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from sqlalchemy.sql.elements import ColumnElement

from app.api.security import require_api_key
from app.database.models.assistant import WritingAssistant
from app.database.models.generation import (
    ContentFeedback,
    GeneratedContent,
    GenerationTask,
    StyleSignal,
)
from app.database.models.growth import MemoryItem, WritingCase
from app.database.models.retrieval import SearchResult
from app.database.models.script import Script
from app.database.repositories.growth import GrowthRepository
from app.database.session import get_db
from app.experts.loader import load_experts
from app.experts.router import select_expert
from app.experts.schema import ExpertDefinition
from app.schemas.admin import (
    AdminDashboardResponse,
    AdminExpertResponse,
    AssistantTrainingSummaryResponse,
    BulkMemoryTransitionItem,
    BulkMemoryTransitionRequest,
    BulkMemoryTransitionResponse,
    ExpertRoutePreviewRequest,
    ExpertRoutePreviewResponse,
    ExpertSignalSummary,
)
from app.schemas.memories import MemoryGovernanceResponse, MemoryStatus
from app.services.memory_governance import MemoryGovernanceService
from app.services.training_service import TrainingService
from app.version import __version__

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_api_key)])


@router.get("/dashboard", response_model=AdminDashboardResponse)
def dashboard(db: Annotated[Session, Depends(get_db)]) -> AdminDashboardResponse:
    return AdminDashboardResponse(
        version=__version__,
        counts={
            "assistants": _count_rows(db, WritingAssistant),
            "scripts": _count_rows(db, Script),
            "cases": _count_rows(db, WritingCase),
            "generation_tasks": _count_rows(db, GenerationTask),
            "generated_contents": _count_rows(db, GeneratedContent),
            "feedback": _count_rows(db, ContentFeedback),
            "memories": _count_rows(db, MemoryItem),
            "search_results": _count_rows(db, SearchResult),
            "pending_memories": _count_filtered(db, MemoryItem, MemoryItem.status == "candidate"),
            "active_memories": _count_filtered(db, MemoryItem, MemoryItem.status == "active"),
        },
        feedback_by_rating=_group_count(db, ContentFeedback.rating, ContentFeedback),
        memories_by_status=_group_count(db, MemoryItem.status, MemoryItem),
        expert_signals=_expert_signal_summaries(db),
    )


@router.get(
    "/assistants/{assistant_id}/training",
    response_model=AssistantTrainingSummaryResponse,
)
def assistant_training_summary(
    assistant_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> AssistantTrainingSummaryResponse:
    try:
        return AssistantTrainingSummaryResponse.model_validate(
            TrainingService(db).assistant_summary(assistant_id)
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/memories/governance", response_model=list[MemoryGovernanceResponse])
def memory_governance(
    db: Annotated[Session, Depends(get_db)],
    status: Annotated[MemoryStatus | None, Query()] = None,
    assistant_id: Annotated[int | None, Query()] = None,
    expert_id: Annotated[int | None, Query()] = None,
) -> list[MemoryGovernanceResponse]:
    return [
        MemoryGovernanceResponse.model_validate(item)
        for item in MemoryGovernanceService(db).list_items(
            status=status,
            assistant_id=assistant_id,
            expert_id=expert_id,
        )
    ]


@router.post("/memories/bulk-transition", response_model=BulkMemoryTransitionResponse)
def bulk_transition_memories(
    payload: BulkMemoryTransitionRequest,
    db: Annotated[Session, Depends(get_db)],
) -> BulkMemoryTransitionResponse:
    repository = GrowthRepository(db)
    target_status = {
        "approve": "active",
        "reject": "rejected",
        "disable": "disabled",
        "deprecated": "deprecated",
    }[payload.action]
    default_note = f"admin bulk transition: {payload.action}"
    updated: list[BulkMemoryTransitionItem] = []
    not_found: list[int] = []
    for memory_id in payload.memory_ids:
        memory = repository.get_memory(memory_id)
        if not memory:
            not_found.append(memory_id)
            continue
        previous_status = memory.status
        transitioned = repository.transition_memory(
            memory_id,
            target_status,
            note=payload.note or default_note,
        )
        updated.append(
            BulkMemoryTransitionItem(
                id=transitioned.id,
                previous_status=previous_status,
                status=transitioned.status,
            )
        )
    return BulkMemoryTransitionResponse(updated=updated, not_found=not_found)


@router.get("/experts", response_model=list[AdminExpertResponse])
def list_experts(db: Annotated[Session, Depends(get_db)]) -> list[AdminExpertResponse]:
    task_counts = _expert_task_counts(db)
    signal_summaries = {item.expert_id: item for item in _expert_signal_summaries(db)}
    return [
        _expert_response(expert, task_counts, signal_summaries)
        for expert in load_experts().values()
    ]


@router.post("/experts/route-preview", response_model=ExpertRoutePreviewResponse)
def route_preview(
    payload: ExpertRoutePreviewRequest,
    db: Annotated[Session, Depends(get_db)],
) -> ExpertRoutePreviewResponse:
    selection = select_expert(
        script_tags=payload.script_tags,
        instruction=payload.instruction,
        requested_expert_id=payload.requested_expert_id,
    )
    task_counts = _expert_task_counts(db)
    signal_summaries = {item.expert_id: item for item in _expert_signal_summaries(db)}
    return ExpertRoutePreviewResponse(
        selected_expert=_expert_response(selection.expert, task_counts, signal_summaries),
        reason=selection.reason,
        score=selection.score,
    )


def _count_rows(db: Session, model: type[Any]) -> int:
    return int(db.scalar(select(func.count()).select_from(model)) or 0)


def _count_filtered(db: Session, model: type[Any], condition: ColumnElement[bool]) -> int:
    statement = select(func.count()).select_from(model).where(condition)
    return int(db.scalar(statement) or 0)


def _group_count(db: Session, column: Any, model: type[Any]) -> dict[str, int]:
    rows = db.execute(select(column, func.count()).select_from(model).group_by(column)).all()
    return {str(key): int(count) for key, count in rows}


def _expert_task_counts(db: Session) -> dict[str, int]:
    rows = db.execute(
        select(GenerationTask.selected_expert_id, func.count()).group_by(
            GenerationTask.selected_expert_id
        )
    ).all()
    return {str(expert_id): int(count) for expert_id, count in rows}


def _expert_signal_summaries(db: Session) -> list[ExpertSignalSummary]:
    signals = list(db.scalars(select(StyleSignal)))
    grouped: dict[str, list[StyleSignal]] = {}
    for signal in signals:
        grouped.setdefault(signal.expert_id, []).append(signal)

    summaries: list[ExpertSignalSummary] = []
    for expert_id, expert_signals in sorted(grouped.items()):
        positive_count = sum(1 for item in expert_signals if item.signal_type == "positive")
        negative_count = sum(1 for item in expert_signals if item.signal_type == "negative")
        neutral_count = sum(1 for item in expert_signals if item.signal_type == "neutral")
        reason_tags = Counter(
            tag for signal in expert_signals for tag in signal.reason_tags if tag.strip()
        )
        summaries.append(
            ExpertSignalSummary(
                expert_id=expert_id,
                positive_count=positive_count,
                negative_count=negative_count,
                neutral_count=neutral_count,
                score=sum(item.weight for item in expert_signals),
                top_reason_tags=[tag for tag, _ in reason_tags.most_common(5)],
            )
        )
    return summaries


def _expert_response(
    expert: ExpertDefinition,
    task_counts: dict[str, int],
    signal_summaries: dict[str, ExpertSignalSummary],
) -> AdminExpertResponse:
    signal = signal_summaries.get(expert.id)
    return AdminExpertResponse(
        id=expert.id,
        version=expert.version,
        name=expert.name,
        status=expert.status,
        description=expert.description,
        routing=expert.routing,
        style=expert.style,
        allowed_skills=expert.allowed_skills,
        task_count=task_counts.get(expert.id, 0),
        signal_score=signal.score if signal else 0.0,
        positive_signals=signal.positive_count if signal else 0,
        negative_signals=signal.negative_count if signal else 0,
    )
