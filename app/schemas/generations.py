from typing import Literal

from pydantic import BaseModel, Field


class GenerationRequest(BaseModel):
    script_name: str = Field(min_length=1, max_length=128)
    assistant_id: int | None = None
    platform: Literal["douyin"] = "douyin"
    user_instruction: str | None = None
    expert_id: str | None = None
    allow_web_search: bool = False
    variant_count: int = Field(default=3, ge=1, le=5)


class SelectedExpert(BaseModel):
    id: str
    version: str
    reason: str


class GeneratedVariant(BaseModel):
    id: int
    content: str
    review_status: str
    review_issues: list[dict[str, object]]


class GenerationResponse(BaseModel):
    task_id: int
    status: str
    selected_expert: SelectedExpert
    variants: list[GeneratedVariant]
    warnings: list[str]
    trace: dict[str, object]


class ArticleGenerationRequest(BaseModel):
    assistant_id: int
    expert_id: int
    topic: str = Field(min_length=1, max_length=255)
    word_count: int = Field(default=1200, ge=100, le=10000)
    requirements: str | None = None
    allow_web_search: bool = False
    source_type: Literal["general", "script"] = "general"
    script_name: str | None = Field(default=None, max_length=128)


class ArticleGenerationResponse(BaseModel):
    task_id: int
    status: str
    assistant_id: int
    expert_id: int
    titles: list[str]
    content_id: int
    content: str
    warnings: list[str]
    trace: dict[str, object]
