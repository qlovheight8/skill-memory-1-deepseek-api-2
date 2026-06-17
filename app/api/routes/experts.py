from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.security import require_api_key
from app.database.repositories.assistants import AssistantRepository, ExpertRepository
from app.database.session import get_db
from app.schemas.experts import WritingExpertCreate, WritingExpertResponse, WritingExpertUpdate

router = APIRouter(prefix="/experts", tags=["experts"], dependencies=[Depends(require_api_key)])


@router.post("", response_model=WritingExpertResponse, status_code=status.HTTP_201_CREATED)
def create_expert(
    payload: WritingExpertCreate,
    db: Annotated[Session, Depends(get_db)],
) -> WritingExpertResponse:
    if not AssistantRepository(db).get(payload.assistant_id):
        raise HTTPException(status_code=404, detail="Assistant not found")
    repository = ExpertRepository(db)
    if repository.get_by_name(payload.assistant_id, payload.name):
        raise HTTPException(status_code=409, detail="Expert name already exists")
    return WritingExpertResponse.model_validate(repository.create(payload))


@router.get("", response_model=list[WritingExpertResponse])
def list_experts(
    db: Annotated[Session, Depends(get_db)],
    assistant_id: Annotated[int | None, Query()] = None,
    status: Annotated[str | None, Query()] = None,
) -> list[WritingExpertResponse]:
    return [
        WritingExpertResponse.model_validate(item)
        for item in ExpertRepository(db).list_all(assistant_id=assistant_id, status=status)
    ]


@router.get("/{expert_id}", response_model=WritingExpertResponse)
def get_expert(expert_id: int, db: Annotated[Session, Depends(get_db)]) -> WritingExpertResponse:
    item = ExpertRepository(db).get(expert_id)
    if not item:
        raise HTTPException(status_code=404, detail="Expert not found")
    return WritingExpertResponse.model_validate(item)


@router.patch("/{expert_id}", response_model=WritingExpertResponse)
def update_expert(
    expert_id: int,
    payload: WritingExpertUpdate,
    db: Annotated[Session, Depends(get_db)],
) -> WritingExpertResponse:
    repository = ExpertRepository(db)
    current = repository.get(expert_id)
    if not current:
        raise HTTPException(status_code=404, detail="Expert not found")
    if payload.name:
        existing = repository.get_by_name(current.assistant_id, payload.name)
        if existing and existing.id != expert_id:
            raise HTTPException(status_code=409, detail="Expert name already exists")
    updated = repository.update(expert_id, payload)
    if not updated:
        raise HTTPException(status_code=404, detail="Expert not found")
    return WritingExpertResponse.model_validate(updated)


@router.post("/{expert_id}/disable", response_model=WritingExpertResponse)
def disable_expert(
    expert_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> WritingExpertResponse:
    return _transition_expert(expert_id, "disabled", db)


@router.post("/{expert_id}/archive", response_model=WritingExpertResponse)
def archive_expert(
    expert_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> WritingExpertResponse:
    return _transition_expert(expert_id, "archived", db)


@router.post("/{expert_id}/delete", response_model=WritingExpertResponse)
def delete_expert(expert_id: int, db: Annotated[Session, Depends(get_db)]) -> WritingExpertResponse:
    return _transition_expert(expert_id, "deleted", db)


@router.post("/{expert_id}/restore", response_model=WritingExpertResponse)
def restore_expert(
    expert_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> WritingExpertResponse:
    return _transition_expert(expert_id, "disabled", db)


def _transition_expert(
    expert_id: int,
    status_value: str,
    db: Session,
) -> WritingExpertResponse:
    repository = ExpertRepository(db)
    item = repository.update(expert_id, WritingExpertUpdate(status=status_value))
    if not item:
        raise HTTPException(status_code=404, detail="Expert not found")
    return WritingExpertResponse.model_validate(item)
