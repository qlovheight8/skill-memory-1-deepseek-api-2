from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

ExpertStatus = Literal["active", "disabled", "archived", "deleted"]


class WritingExpertCreate(BaseModel):
    assistant_id: int
    name: str = Field(min_length=1, max_length=128)
    expert_type: str = Field(default="general", min_length=1, max_length=64)
    description: str | None = None
    style_profile: str | None = None
    structure_rules: list[str] = Field(default_factory=list)
    forbidden_rules: list[str] = Field(default_factory=list)
    default_prompt: str | None = None
    status: ExpertStatus = "active"
    metadata_json: dict[str, object] = Field(default_factory=dict)


class WritingExpertUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    expert_type: str | None = Field(default=None, min_length=1, max_length=64)
    description: str | None = None
    style_profile: str | None = None
    structure_rules: list[str] | None = None
    forbidden_rules: list[str] | None = None
    default_prompt: str | None = None
    status: ExpertStatus | None = None
    metadata_json: dict[str, object] | None = None


class WritingExpertResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    assistant_id: int
    name: str
    expert_type: str
    description: str | None
    style_profile: str | None
    structure_rules: list[str]
    forbidden_rules: list[str]
    default_prompt: str | None
    status: str
    metadata_json: dict[str, object]
    created_at: datetime
    updated_at: datetime
