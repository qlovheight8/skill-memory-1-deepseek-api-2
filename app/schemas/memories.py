from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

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
