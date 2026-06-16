from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.security import require_api_key
from app.database.repositories.scripts import ScriptRepository
from app.database.session import get_db
from app.schemas.scripts import MaterialCreate, MaterialResponse, ScriptCreate, ScriptResponse

router = APIRouter(prefix="/scripts", tags=["scripts"], dependencies=[Depends(require_api_key)])


@router.post("", response_model=ScriptResponse, status_code=status.HTTP_201_CREATED)
def create_script(
    payload: ScriptCreate,
    db: Annotated[Session, Depends(get_db)],
) -> ScriptResponse:
    repository = ScriptRepository(db)
    if repository.get_by_name(payload.name):
        raise HTTPException(status_code=409, detail="Script name already exists")
    script = repository.create(payload)
    return ScriptResponse.model_validate(script)


@router.get("", response_model=list[ScriptResponse])
def list_scripts(db: Annotated[Session, Depends(get_db)]) -> list[ScriptResponse]:
    return [ScriptResponse.model_validate(item) for item in ScriptRepository(db).list_all()]


@router.post(
    "/{script_id}/materials",
    response_model=MaterialResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_material(
    script_id: int,
    payload: MaterialCreate,
    db: Annotated[Session, Depends(get_db)],
) -> MaterialResponse:
    repository = ScriptRepository(db)
    if not repository.get(script_id):
        raise HTTPException(status_code=404, detail="Script not found")
    return MaterialResponse.model_validate(repository.add_material(script_id, payload))
