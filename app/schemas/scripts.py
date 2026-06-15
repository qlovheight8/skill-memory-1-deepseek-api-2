from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class ScriptCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    summary: str = Field(min_length=1)
    tags: list[str] = Field(default_factory=list)


class ScriptResponse(ScriptCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    created_at: datetime


class MaterialCreate(BaseModel):
    content: str = Field(min_length=1)
    spoiler_level: Literal["public", "internal", "spoiler"] = "public"
    source_title: str = Field(min_length=1, max_length=255)
    source_url: str | None = None
    is_verified: bool = False
    metadata_json: dict[str, Any] = Field(default_factory=dict)


class MaterialResponse(MaterialCreate):
    model_config = ConfigDict(from_attributes=True)

    id: int
    script_id: int
    created_at: datetime

