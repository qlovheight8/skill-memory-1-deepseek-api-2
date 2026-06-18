from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.security import require_api_key
from app.database.repositories.assistants import AssistantRepository, ExpertRepository
from app.database.repositories.growth import GrowthRepository
from app.database.session import get_db
from app.schemas.cases import (
    CaseCreate,
    CaseExtractionResponse,
    CaseInsightResponse,
    CaseResponse,
    CaseStatus,
    CaseStatusResponse,
)
from app.services.insight_extractor import CaseInsightExtractor

router = APIRouter(prefix="/cases", tags=["cases"], dependencies=[Depends(require_api_key)])


@router.post("", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
def create_case(payload: CaseCreate, db: Annotated[Session, Depends(get_db)]) -> CaseResponse:
    _validate_case_target(payload, db)
    return CaseResponse.model_validate(GrowthRepository(db).create_case(payload))


@router.get("", response_model=list[CaseResponse])
def list_cases(
    db: Annotated[Session, Depends(get_db)],
    assistant_id: Annotated[int | None, Query()] = None,
    expert_id: Annotated[int | None, Query()] = None,
    status: Annotated[CaseStatus | None, Query()] = None,
) -> list[CaseResponse]:
    return [
        CaseResponse.model_validate(item)
        for item in GrowthRepository(db).list_cases(
            assistant_id=assistant_id,
            expert_id=expert_id,
            status=status,
        )
    ]


@router.post("/{case_id}/extract", response_model=CaseExtractionResponse)
def extract_case(case_id: int, db: Annotated[Session, Depends(get_db)]) -> CaseExtractionResponse:
    repository = GrowthRepository(db)
    case = repository.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    if case.status != "active":
        raise HTTPException(status_code=400, detail="Case is not active")
    assistant = AssistantRepository(db).get(case.assistant_id) if case.assistant_id else None
    expert = ExpertRepository(db).get(case.expert_id) if case.expert_id else None
    draft = CaseInsightExtractor().extract(case, assistant=assistant, expert=expert)
    insight = repository.create_insight(
        case_id=case.id,
        summary=draft.summary,
        techniques=draft.techniques,
        tone_tags=draft.tone_tags,
        structure=draft.structure,
        risks=draft.risks,
    )
    memories = [
        repository.create_memory(
            memory_type=memory_draft.memory_type,
            content=memory_draft.content,
            confidence=min(round(memory_draft.confidence, 2), 0.9),
            metadata_json={
                "case_id": case.id,
                "assistant_id": case.assistant_id,
                "expert_id": case.expert_id,
                "memory_scope": case.memory_scope,
                "platform": case.platform,
                "script_tags": case.script_tags,
                "dimension": memory_draft.dimension,
                **draft.metadata,
                **memory_draft.metadata,
            },
            evidence_type="case_insight",
            evidence_id=insight.id,
            assistant_id=case.assistant_id,
            expert_id=case.expert_id,
            scope=case.memory_scope,
            note=(
                f"Candidate {memory_draft.dimension} memory extracted from a fed writing case; "
                "requires approval."
            ),
        )
        for memory_draft in draft.memory_drafts
    ]
    if not memories:
        raise HTTPException(status_code=400, detail="No trainable dimensions found in case")
    return CaseExtractionResponse(
        case_id=case.id,
        insight=CaseInsightResponse.model_validate(insight),
        memory_id=memories[0].id,
        memory_ids=[item.id for item in memories],
        dimensions=[item.dimension for item in draft.memory_drafts],
        memory_status=memories[0].status,
    )


@router.get("/{case_id}/insights", response_model=list[CaseInsightResponse])
def list_insights(
    case_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> list[CaseInsightResponse]:
    repository = GrowthRepository(db)
    if not repository.get_case(case_id):
        raise HTTPException(status_code=404, detail="Case not found")
    return [CaseInsightResponse.model_validate(item) for item in repository.list_insights(case_id)]


@router.post("/{case_id}/disable", response_model=CaseStatusResponse)
def disable_case(case_id: int, db: Annotated[Session, Depends(get_db)]) -> CaseStatusResponse:
    return _transition_case(case_id, "disabled", db)


@router.post("/{case_id}/archive", response_model=CaseStatusResponse)
def archive_case(case_id: int, db: Annotated[Session, Depends(get_db)]) -> CaseStatusResponse:
    return _transition_case(case_id, "archived", db)


@router.post("/{case_id}/delete", response_model=CaseStatusResponse)
def delete_case(case_id: int, db: Annotated[Session, Depends(get_db)]) -> CaseStatusResponse:
    return _transition_case(case_id, "deleted", db)


@router.post("/{case_id}/restore", response_model=CaseStatusResponse)
def restore_case(case_id: int, db: Annotated[Session, Depends(get_db)]) -> CaseStatusResponse:
    return _transition_case(case_id, "disabled", db)


def _transition_case(
    case_id: int,
    status_value: str,
    db: Session,
) -> CaseStatusResponse:
    repository = GrowthRepository(db)
    item = repository.get_case(case_id)
    if not item:
        raise HTTPException(status_code=404, detail="Case not found")
    previous = item.status
    updated = repository.transition_case(case_id, status_value)
    return CaseStatusResponse(id=updated.id, previous_status=previous, status=updated.status)


def _validate_case_target(payload: CaseCreate, db: Session) -> None:
    if payload.assistant_id:
        assistant = AssistantRepository(db).get(payload.assistant_id)
        if not assistant:
            raise HTTPException(status_code=404, detail="Assistant not found")
        if assistant.status != "active":
            raise HTTPException(status_code=400, detail="Assistant is not active")
    if payload.expert_id:
        expert = ExpertRepository(db).get(payload.expert_id)
        if not expert:
            raise HTTPException(status_code=404, detail="Expert not found")
        if expert.status != "active":
            raise HTTPException(status_code=400, detail="Expert is not active")
        if payload.assistant_id and expert.assistant_id != payload.assistant_id:
            raise HTTPException(status_code=400, detail="Expert does not belong to assistant")
        if payload.memory_scope != "expert":
            raise HTTPException(status_code=400, detail="Expert cases must use expert scope")
    if payload.memory_scope == "expert" and not payload.expert_id:
        raise HTTPException(status_code=400, detail="Expert scope requires expert_id")
