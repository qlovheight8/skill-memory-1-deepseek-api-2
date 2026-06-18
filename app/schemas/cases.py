from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

CaseStatus = Literal["active", "disabled", "archived", "deleted"]
MemoryDimension = Literal[
    "title_pattern",
    "opening_hook",
    "body_structure",
    "tone_style",
    "turning_point",
    "cta_style",
    "risk_rule",
]
RightsStatus = Literal["owned", "authorized", "public_reference", "unknown"]


class CaseCreate(BaseModel):
    assistant_id: int | None = None
    expert_id: int | None = None
    memory_scope: Literal["global", "assistant", "expert"] = "assistant"
    title: str = Field(min_length=1, max_length=255)
    content: str = Field(min_length=1)
    platform: str = "douyin"
    script_tags: list[str] = Field(default_factory=list)
    source_type: str = "manual"
    source_url: str | None = None
    quality_score: float | None = Field(default=None, ge=0, le=10)
    learning_focus: list[MemoryDimension] = Field(default_factory=list)
    review_note: str | None = None
    rights_status: RightsStatus = "unknown"
    status: CaseStatus = "active"


class CaseStatusResponse(BaseModel):
    id: int
    previous_status: str
    status: str


class CaseResponse(CaseCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    assistant_id: int | None
    expert_id: int | None
    memory_scope: Literal["global", "assistant", "expert"]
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
    memory_ids: list[int]
    dimensions: list[MemoryDimension]
    memory_status: str
