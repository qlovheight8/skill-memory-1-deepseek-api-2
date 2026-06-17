from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class CaseCreate(BaseModel):
    assistant_id: int | None = None
    title: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)
    platform: str = "douyin"
    script_tags: list[str] = Field(default_factory=list)
    source_type: str = "manual"
    source_url: str | None = None
    quality_score: float | None = Field(default=None, ge=0, le=10)


class CaseResponse(CaseCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    assistant_id: int | None
    created_at: datetime


class CaseInsightResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int
    summary: str
    techniques: list[dict[str, object]]
    tone_tags: list[str]
    structure: dict[str, object]
    risks: list[str]
    created_at: datetime


class CaseExtractionResponse(BaseModel):
    case_id: int
    insight: CaseInsightResponse
    memory_id: int
    memory_status: str
