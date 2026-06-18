from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.experts.schema import RoutingRules, StyleRules


class ExpertSignalSummary(BaseModel):
    expert_id: str
    positive_count: int = 0
    negative_count: int = 0
    neutral_count: int = 0
    score: float = 0.0
    top_reason_tags: list[str] = Field(default_factory=list)


class AdminDashboardResponse(BaseModel):
    version: str
    counts: dict[str, int]
    feedback_by_rating: dict[str, int]
    memories_by_status: dict[str, int]
    expert_signals: list[ExpertSignalSummary]


class BulkMemoryTransitionRequest(BaseModel):
    memory_ids: list[int] = Field(min_length=1)
    action: Literal["approve", "reject", "disable", "deprecated"]
    note: str | None = None


class BulkMemoryTransitionItem(BaseModel):
    id: int
    previous_status: str
    status: str


class BulkMemoryTransitionResponse(BaseModel):
    updated: list[BulkMemoryTransitionItem]
    not_found: list[int] = Field(default_factory=list)


class AdminExpertResponse(BaseModel):
    id: str
    version: str
    name: str
    status: str
    description: str
    routing: RoutingRules
    style: StyleRules
    allowed_skills: list[str]
    task_count: int = 0
    signal_score: float = 0.0
    positive_signals: int = 0
    negative_signals: int = 0


class ExpertRoutePreviewRequest(BaseModel):
    script_tags: list[str] = Field(default_factory=list)
    instruction: str | None = None
    requested_expert_id: str | None = None


class ExpertRoutePreviewResponse(BaseModel):
    selected_expert: AdminExpertResponse
    reason: str
    score: int


class TrainingMemoryPreview(BaseModel):
    id: int
    expert_id: int | None
    scope: str
    memory_type: str
    confidence: float
    evidence_count: int
    content: str
    metadata_json: dict[str, object]


class TrainingGenerationPreview(BaseModel):
    id: int
    status: str
    content_type: str
    writing_expert_id: int | None
    memory_ids: list[int]
    topic: object | None = None
    created_at: datetime


class TrainingMemoryUsage(BaseModel):
    memory_id: int
    use_count: int


class AssistantTrainingSummaryResponse(BaseModel):
    assistant_id: int
    assistant_name: str
    platform: str
    status: str
    readiness_score: int
    training_status: str
    counts: dict[str, int]
    profile: dict[str, object]
    top_memories: list[TrainingMemoryPreview]
    recent_generations: list[TrainingGenerationPreview]
    memory_usage: list[TrainingMemoryUsage]
    diversity: dict[str, object] = Field(default_factory=dict)
    dimension_coverage: dict[str, int] = Field(default_factory=dict)
    memory_effectiveness: list[dict[str, object]] = Field(default_factory=list)
    low_effect_memories: list[int] = Field(default_factory=list)
    training_recommendations: list[str] = Field(default_factory=list)
