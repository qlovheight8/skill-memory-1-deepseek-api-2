from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

MemoryStatus = Literal[
    "candidate",
    "active",
    "rejected",
    "disabled",
    "deprecated",
    "archived",
    "deleted",
]


class MemoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    assistant_id: int | None
    expert_id: int | None
    memory_type: str
    scope: str
    content: str
    status: str
    confidence: float
    evidence_count: int
    metadata_json: dict[str, object]
    created_at: datetime
    updated_at: datetime


class MemoryStatusResponse(BaseModel):
    id: int
    previous_status: str
    status: str


class MemoryReviewRequest(BaseModel):
    action: Literal[
        "approve",
        "reject",
        "disable",
        "archive",
        "delete",
        "restore",
        "edit_approve",
        "merge",
    ]
    note: str | None = None
    content: str | None = Field(default=None, min_length=1)
    merge_target_id: int | None = None


class GovernanceWarningResponse(BaseModel):
    memory_id: int
    severity: str
    reason: str


class MemoryGovernanceResponse(BaseModel):
    id: int
    assistant_id: int | None
    expert_id: int | None
    memory_type: str
    scope: str
    content: str
    status: str
    confidence: float
    evidence_count: int
    metadata_json: dict[str, object]
    quality_score: int
    quality_notes: list[str]
    duplicate_warnings: list[GovernanceWarningResponse]
    conflict_warnings: list[GovernanceWarningResponse]
    risk_warnings: list[str]
    impact_preview: str
    suggested_action: str
    created_at: datetime
    updated_at: datetime
