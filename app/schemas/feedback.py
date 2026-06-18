from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class FeedbackCreate(BaseModel):
    rating: Literal["good", "bad", "neutral"]
    reason_tags: list[str] = Field(default_factory=list)
    comment: str | None = None
    edited_content: str | None = None


class FeedbackResponse(FeedbackCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    generated_content_id: int
    created_at: datetime
    candidate_memory_ids: list[int] = Field(default_factory=list)
    extracted_dimensions: list[str] = Field(default_factory=list)
