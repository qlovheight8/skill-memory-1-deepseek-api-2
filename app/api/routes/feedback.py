from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.repositories.generations import GenerationRepository
from app.database.session import get_db
from app.schemas.feedback import FeedbackCreate, FeedbackResponse

router = APIRouter(prefix="/generated-contents", tags=["feedback"])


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
    if not repository.get_content(content_id):
        raise HTTPException(status_code=404, detail="Generated content not found")
    return FeedbackResponse.model_validate(repository.add_feedback(content_id, payload))

