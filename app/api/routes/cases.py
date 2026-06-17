from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.security import require_api_key
from app.database.repositories.assistants import AssistantRepository
from app.database.repositories.growth import GrowthRepository
from app.database.session import get_db
from app.schemas.cases import (
    CaseCreate,
    CaseExtractionResponse,
    CaseInsightResponse,
    CaseResponse,
)
from app.services.insight_extractor import CaseInsightExtractor

router = APIRouter(prefix="/cases", tags=["cases"], dependencies=[Depends(require_api_key)])


@router.post("", response_model=CaseResponse, status_code=status.HTTP_201_CREATED)
def create_case(payload: CaseCreate, db: Annotated[Session, Depends(get_db)]) -> CaseResponse:
    if payload.assistant_id and not AssistantRepository(db).get(payload.assistant_id):
        raise HTTPException(status_code=404, detail="Assistant not found")
    return CaseResponse.model_validate(GrowthRepository(db).create_case(payload))


@router.get("", response_model=list[CaseResponse])
def list_cases(
    db: Annotated[Session, Depends(get_db)],
    assistant_id: Annotated[int | None, Query()] = None,
) -> list[CaseResponse]:
    return [
        CaseResponse.model_validate(item)
        for item in GrowthRepository(db).list_cases(assistant_id=assistant_id)
    ]


@router.post("/{case_id}/extract", response_model=CaseExtractionResponse)
def extract_case(case_id: int, db: Annotated[Session, Depends(get_db)]) -> CaseExtractionResponse:
    repository = GrowthRepository(db)
    case = repository.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    draft = CaseInsightExtractor().extract(case)
    insight = repository.create_insight(
        case_id=case.id,
        summary=draft.summary,
        techniques=draft.techniques,
        tone_tags=draft.tone_tags,
        structure=draft.structure,
        risks=draft.risks,
    )
    memory = repository.create_memory(
        memory_type=draft.memory_type,
        content=draft.memory_content,
        confidence=draft.confidence,
        metadata_json={
            "case_id": case.id,
            "assistant_id": case.assistant_id,
            "platform": case.platform,
            "script_tags": case.script_tags,
        },
        evidence_type="case_insight",
        evidence_id=insight.id,
        assistant_id=case.assistant_id,
        note="从投喂案例提炼出的候选经验，需人工批准后才参与生成",
    )
    return CaseExtractionResponse(
        case_id=case.id,
        insight=CaseInsightResponse.model_validate(insight),
        memory_id=memory.id,
        memory_status=memory.status,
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
