from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.security import require_api_key
from app.database.repositories.assistants import AssistantRepository
from app.database.session import get_db
from app.schemas.assistants import (
    BootstrapWorkspaceResponse,
    WritingAssistantCreate,
    WritingAssistantResponse,
    WritingAssistantUpdate,
)
from app.services.default_workspace import bootstrap_default_workspace

router = APIRouter(
    prefix="/assistants",
    tags=["assistants"],
    dependencies=[Depends(require_api_key)],
)


@router.post(
    "/bootstrap-defaults",
    response_model=BootstrapWorkspaceResponse,
    status_code=status.HTTP_201_CREATED,
)
def bootstrap_defaults(
    db: Annotated[Session, Depends(get_db)],
) -> BootstrapWorkspaceResponse:
    return BootstrapWorkspaceResponse.model_validate(bootstrap_default_workspace(db))


@router.post("", response_model=WritingAssistantResponse, status_code=status.HTTP_201_CREATED)
def create_assistant(
    payload: WritingAssistantCreate,
    db: Annotated[Session, Depends(get_db)],
) -> WritingAssistantResponse:
    repository = AssistantRepository(db)
    if repository.get_by_name(payload.name):
        raise HTTPException(status_code=409, detail="Assistant name already exists")
    return WritingAssistantResponse.model_validate(repository.create(payload))


@router.get("", response_model=list[WritingAssistantResponse])
def list_assistants(
    db: Annotated[Session, Depends(get_db)],
    status: Annotated[str | None, Query()] = None,
) -> list[WritingAssistantResponse]:
    return [
        WritingAssistantResponse.model_validate(item)
        for item in AssistantRepository(db).list_all(status=status)
    ]


@router.get("/{assistant_id}", response_model=WritingAssistantResponse)
def get_assistant(
    assistant_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> WritingAssistantResponse:
    item = AssistantRepository(db).get(assistant_id)
    if not item:
        raise HTTPException(status_code=404, detail="Assistant not found")
    return WritingAssistantResponse.model_validate(item)


@router.patch("/{assistant_id}", response_model=WritingAssistantResponse)
def update_assistant(
    assistant_id: int,
    payload: WritingAssistantUpdate,
    db: Annotated[Session, Depends(get_db)],
) -> WritingAssistantResponse:
    repository = AssistantRepository(db)
    if payload.name:
        existing = repository.get_by_name(payload.name)
        if existing and existing.id != assistant_id:
            raise HTTPException(status_code=409, detail="Assistant name already exists")
    item = repository.update(assistant_id, payload)
    if not item:
        raise HTTPException(status_code=404, detail="Assistant not found")
    return WritingAssistantResponse.model_validate(item)


@router.post("/{assistant_id}/disable", response_model=WritingAssistantResponse)
def disable_assistant(
    assistant_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> WritingAssistantResponse:
    return _transition_assistant(assistant_id, "disabled", db)


@router.post("/{assistant_id}/archive", response_model=WritingAssistantResponse)
def archive_assistant(
    assistant_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> WritingAssistantResponse:
    return _transition_assistant(assistant_id, "archived", db)


@router.post("/{assistant_id}/delete", response_model=WritingAssistantResponse)
def delete_assistant(
    assistant_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> WritingAssistantResponse:
    return _transition_assistant(assistant_id, "deleted", db)


@router.post("/{assistant_id}/restore", response_model=WritingAssistantResponse)
def restore_assistant(
    assistant_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> WritingAssistantResponse:
    return _transition_assistant(assistant_id, "disabled", db)


def _transition_assistant(
    assistant_id: int,
    status_value: str,
    db: Session,
) -> WritingAssistantResponse:
    repository = AssistantRepository(db)
    item = repository.update(assistant_id, WritingAssistantUpdate(status=status_value))
    if not item:
        raise HTTPException(status_code=404, detail="Assistant not found")
    return WritingAssistantResponse.model_validate(item)
