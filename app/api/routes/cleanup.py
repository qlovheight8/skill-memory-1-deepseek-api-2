from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.security import require_api_key
from app.database.session import get_db
from app.schemas.cleanup import (
    CleanupPreviewResponse,
    PermanentDeleteRequest,
    PermanentDeleteResponse,
)
from app.services.cleanup_service import CleanupService

CleanupResource = Literal["assistants", "experts", "cases", "memories"]

router = APIRouter(prefix="/cleanup", tags=["cleanup"], dependencies=[Depends(require_api_key)])


@router.get("/{resource_type}/{resource_id}/preview", response_model=CleanupPreviewResponse)
def preview_cleanup(
    resource_type: CleanupResource,
    resource_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> CleanupPreviewResponse:
    try:
        return CleanupService(db).preview(resource_type, resource_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/{resource_type}/{resource_id}/permanent-delete",
    response_model=PermanentDeleteResponse,
)
def permanently_delete(
    resource_type: CleanupResource,
    resource_id: int,
    payload: PermanentDeleteRequest,
    db: Annotated[Session, Depends(get_db)],
) -> PermanentDeleteResponse:
    if payload.confirmation != "永久删除":
        raise HTTPException(status_code=400, detail="请输入确认词：永久删除")
    try:
        audit_log_id = CleanupService(db).permanently_delete(
            resource_type,
            resource_id,
            reason=payload.reason,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return PermanentDeleteResponse(
        resource_type=resource_type,
        resource_id=resource_id,
        deleted=True,
        audit_log_id=audit_log_id,
    )
