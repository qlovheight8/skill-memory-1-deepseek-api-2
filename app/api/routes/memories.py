from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.security import require_api_key
from app.database.repositories.growth import GrowthRepository
from app.database.session import get_db
from app.schemas.memories import (
    MemoryResponse,
    MemoryReviewRequest,
    MemoryStatus,
    MemoryStatusResponse,
)

router = APIRouter(prefix="/memories", tags=["memories"], dependencies=[Depends(require_api_key)])


@router.get("", response_model=list[MemoryResponse])
def list_memories(
    db: Annotated[Session, Depends(get_db)],
    status: Annotated[MemoryStatus | None, Query()] = None,
    assistant_id: Annotated[int | None, Query()] = None,
    expert_id: Annotated[int | None, Query()] = None,
) -> list[MemoryResponse]:
    return [
        MemoryResponse.model_validate(item)
        for item in GrowthRepository(db).list_memories(
            status=status,
            assistant_id=assistant_id,
            expert_id=expert_id,
        )
    ]


@router.post("/{memory_id}/approve", response_model=MemoryStatusResponse)
def approve_memory(memory_id: int, db: Annotated[Session, Depends(get_db)]) -> MemoryStatusResponse:
    return _transition(memory_id, "active", db, note="人工批准启用")


@router.post("/{memory_id}/reject", response_model=MemoryStatusResponse)
def reject_memory(memory_id: int, db: Annotated[Session, Depends(get_db)]) -> MemoryStatusResponse:
    return _transition(memory_id, "rejected", db, note="人工拒绝")


@router.post("/{memory_id}/disable", response_model=MemoryStatusResponse)
def disable_memory(memory_id: int, db: Annotated[Session, Depends(get_db)]) -> MemoryStatusResponse:
    return _transition(memory_id, "disabled", db, note="人工停用")


@router.post("/{memory_id}/archive", response_model=MemoryStatusResponse)
def archive_memory(memory_id: int, db: Annotated[Session, Depends(get_db)]) -> MemoryStatusResponse:
    return _transition(memory_id, "archived", db, note="人工归档")


@router.post("/{memory_id}/delete", response_model=MemoryStatusResponse)
def delete_memory(memory_id: int, db: Annotated[Session, Depends(get_db)]) -> MemoryStatusResponse:
    return _transition(memory_id, "deleted", db, note="人工软删除")


@router.post("/{memory_id}/restore", response_model=MemoryStatusResponse)
def restore_memory(memory_id: int, db: Annotated[Session, Depends(get_db)]) -> MemoryStatusResponse:
    return _transition(memory_id, "disabled", db, note="人工恢复为停用状态")


@router.post("/{memory_id}/review", response_model=MemoryStatusResponse)
def review_memory(
    memory_id: int,
    payload: MemoryReviewRequest,
    db: Annotated[Session, Depends(get_db)],
) -> MemoryStatusResponse:
    repository = GrowthRepository(db)
    item = repository.get_memory(memory_id)
    if not item:
        raise HTTPException(status_code=404, detail="Memory not found")
    previous = item.status
    if payload.action == "edit_approve":
        if not payload.content:
            raise HTTPException(status_code=400, detail="content is required for edit_approve")
        repository.edit_memory(memory_id, content=payload.content, note=payload.note)
        updated = repository.transition_memory(
            memory_id,
            "active",
            note=payload.note or "manual review: edited and approved",
        )
        return MemoryStatusResponse(id=updated.id, previous_status=previous, status=updated.status)
    if payload.action == "merge":
        if not payload.merge_target_id:
            raise HTTPException(status_code=400, detail="merge_target_id is required for merge")
        try:
            updated = repository.merge_memory(
                memory_id,
                target_memory_id=payload.merge_target_id,
                note=payload.note,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return MemoryStatusResponse(id=updated.id, previous_status=previous, status=updated.status)
    target_status = {
        "approve": "active",
        "reject": "rejected",
        "disable": "disabled",
        "archive": "archived",
        "delete": "deleted",
        "restore": "disabled",
    }[payload.action]
    updated = repository.transition_memory(
        memory_id,
        target_status,
        note=payload.note or f"manual review: {payload.action}",
    )
    return MemoryStatusResponse(id=updated.id, previous_status=previous, status=updated.status)


def _transition(
    memory_id: int,
    status: str,
    db: Session,
    note: str,
) -> MemoryStatusResponse:
    repository = GrowthRepository(db)
    item = repository.get_memory(memory_id)
    if not item:
        raise HTTPException(status_code=404, detail="Memory not found")
    previous = item.status
    updated = repository.transition_memory(memory_id, status, note=note)
    return MemoryStatusResponse(id=updated.id, previous_status=previous, status=updated.status)
