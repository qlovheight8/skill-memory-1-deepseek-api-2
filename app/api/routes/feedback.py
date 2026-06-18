from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.security import require_api_key
from app.database.repositories.assistants import AssistantRepository, ExpertRepository
from app.database.repositories.generations import GenerationRepository
from app.database.repositories.growth import GrowthRepository
from app.database.session import get_db
from app.schemas.feedback import FeedbackCreate, FeedbackResponse
from app.services.feedback_analyzer import FeedbackAnalyzer

router = APIRouter(
    prefix="/generated-contents",
    tags=["feedback"],
    dependencies=[Depends(require_api_key)],
)


@router.post(
    "/{content_id}/feedback",
    response_model=FeedbackResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_feedback(
    content_id: int,
    payload: FeedbackCreate,
    db: Annotated[Session, Depends(get_db)],
) -> FeedbackResponse:
    repository = GenerationRepository(db)
    content = repository.get_content(content_id)
    if not content:
        raise HTTPException(status_code=404, detail="Generated content not found")
    assistant = (
        AssistantRepository(db).get(content.task.assistant_id)
        if content.task.assistant_id
        else None
    )
    expert = (
        ExpertRepository(db).get(content.task.writing_expert_id)
        if content.task.writing_expert_id
        else None
    )
    feedback = repository.add_feedback(content_id, payload)
    preferences = FeedbackAnalyzer().analyze_dimensions(
        original_content=content.content,
        edited_content=payload.edited_content,
        rating=payload.rating,
        reason_tags=payload.reason_tags,
        comment=payload.comment,
        assistant_profile=_assistant_profile(assistant),
        expert_profile=_expert_profile(expert),
    )
    candidate_memories = []
    if preferences:
        memory_scope = "expert" if content.task.writing_expert_id else "assistant"
        candidate_memories = [
            GrowthRepository(db).create_memory(
                memory_type=preference.dimension,
                content=preference.content,
                confidence=preference.confidence,
                metadata_json={
                    **preference.metadata,
                    "writing_expert_id": content.task.writing_expert_id,
                    "memory_scope": memory_scope,
                    "dimension": preference.dimension,
                },
                evidence_type="feedback_diff",
                evidence_id=feedback.id,
                assistant_id=content.task.assistant_id,
                expert_id=content.task.writing_expert_id,
                scope=memory_scope,
                note=(
                    f"Candidate {preference.dimension} memory extracted from feedback; "
                    "it is not activated automatically."
                ),
            )
            for preference in preferences
        ]
    repository.add_style_signal(
        generated_content_id=content.id,
        assistant_id=content.task.assistant_id,
        expert_id=content.task.selected_expert_id,
        expert_version=content.task.selected_expert_version,
        rating=payload.rating,
        reason_tags=payload.reason_tags,
        metadata_json={
            "feedback_id": feedback.id,
            "has_edited_content": bool(payload.edited_content),
            "source": "content_feedback",
        },
        writing_expert_id=content.task.writing_expert_id,
    )
    return FeedbackResponse.model_validate(feedback).model_copy(
        update={
            "candidate_memory_ids": [item.id for item in candidate_memories],
            "extracted_dimensions": [item.dimension for item in preferences],
        }
    )


def _assistant_profile(assistant: object | None) -> str | None:
    if not assistant:
        return None
    return "；".join(
        str(item)
        for item in (
            getattr(assistant, "name", None),
            getattr(assistant, "platform", None),
            getattr(assistant, "style_profile", None),
            getattr(assistant, "target_audience", None),
        )
        if item
    )


def _expert_profile(expert: object | None) -> str | None:
    if not expert:
        return None
    structure_rules = getattr(expert, "structure_rules", None) or []
    return "；".join(
        str(item)
        for item in (
            getattr(expert, "name", None),
            getattr(expert, "expert_type", None),
            getattr(expert, "style_profile", None),
            "，".join(structure_rules),
        )
        if item
    )
