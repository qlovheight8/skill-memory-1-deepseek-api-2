from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

AssistantStatus = Literal["active", "disabled", "archived", "deleted"]


class WritingAssistantCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    platform: str = Field(min_length=1, max_length=64)
    description: str | None = None
    default_word_count: int = Field(default=1200, ge=100, le=10000)
    style_profile: str | None = None
    target_audience: str | None = None
    forbidden_rules: list[str] = Field(default_factory=list)
    status: AssistantStatus = "active"
    metadata_json: dict[str, object] = Field(default_factory=dict)


class WritingAssistantUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=128)
    platform: str | None = Field(default=None, min_length=1, max_length=64)
    description: str | None = None
    default_word_count: int | None = Field(default=None, ge=100, le=10000)
    style_profile: str | None = None
    target_audience: str | None = None
    forbidden_rules: list[str] | None = None
    status: AssistantStatus | None = None
    metadata_json: dict[str, object] | None = None


class WritingAssistantResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    platform: str
    description: str | None
    default_word_count: int
    style_profile: str | None
    target_audience: str | None
    forbidden_rules: list[str]
    status: str
    metadata_json: dict[str, object]
    created_at: datetime
    updated_at: datetime


class BootstrapWorkspaceItem(BaseModel):
    id: int
    name: str
    created: bool
    status: str


class BootstrapExpertItem(BaseModel):
    id: int
    assistant_id: int
    name: str
    expert_type: str
    created: bool
    status: str


class BootstrapWorkspaceResponse(BaseModel):
    assistants: list[BootstrapWorkspaceItem]
    experts: list[BootstrapExpertItem]
